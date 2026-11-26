# Wearables System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Everything a character wears becomes a found, real item in eleven slots, with clothing
effects, an issued respawn kit, death drops, NPC outfits that can drop, and no customizer picks.

**Architecture:** Extend the existing item system (`Config/Items`, `Util/ItemRoll`, `Util/GearStats`,
`InventoryService`) with a `Clothing` item kind and multi-slot equipping, put the new rules in
small pure modules with specs, and let `AppearanceService` dress characters from what they wear plus
their own Roblox avatar's face, skin and hair. Art is out of scope: clothing items point at existing
look styles until the clothing plan (3) and the gas-mask plan (2) replace them.

**Tech Stack:** Luau (strict), Rojo, StyLua, Selene, luau-lsp; Studio playtests through the QA hook
(`ServerStorage.AG_DevQA`); a tiny in-repo spec runner (Task 1).

**Spec:** `docs/superpowers/specs/2026-11-26-wearables-design.md`

## Global Constraints

- Eleven slots: Head, Face, Gas mask, Top, Outerwear, Bottom, Vest, Belt, Pack, Gloves, Boots.
- Saved slot ids stay as they are so no equipped map needs migrating: `Mask` (shown "Gas mask"),
  `Chest` ("Vest"), `Backpack` ("Pack"), `Holster` ("Belt"), `Gloves`, `Boots`. New ids: `Head`,
  `Face`, `Top`, `Outerwear`, `Bottom`.
- Gear slots keep today's rules (rolled rarity, gear score, brands, set bonuses, talents, stats).
- Clothing rolls rarity (same six tiers and weights) and effects from: `armor`, `radResist`,
  `concealment`, `carry`; no brands, set bonuses or talents. Starting clothes have no effects.
- Clothing armour adds to the single armour pool (`MaxArmor`).
- Issued items (the respawn kit) can't be looted, sold, traded, stashed or dropped, and vanish on
  death. Kit: worn shirt and trousers, GM-41 (`Gear_Lantern_Mask`, Worn) with one Filter, the P9
  (Worn, magazine loaded), and the knife (unchanged, never issued, never dropped).
- On death on the surface everything carried and worn drops except the knife; issued items vanish.
- No wearable is chosen in a menu. Face, skin tone and hair come from the player's Roblox avatar.
- Never publish; uploads only to the owner's account. Commit as
  `git -c user.name=sherrillbird06 -c user.email=sherrillbird06@gmail.com commit`, message ending
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Every task ends with `bash scripts/check.sh` passing.

## Review Focus

- A one-piece suit (coveralls: Top + Bottom) equipped over a worn shirt and trousers: both are
  unequipped and stay in the pack; taking the suit off leaves both slots empty (Task 3 spec).
- A player who rejoins after logging out alive keeps their issued kit and isn't given a second one
  (Task 6 playtest).
- Issued stacks never merge with found stacks of the same item (a found Filter stays sellable)
  (Task 5 spec).
- A dead player's drop pile contains no issued item and never the knife (Task 6 playtest).
- Concealment and radiation resistance stay inside their caps however many pieces are stacked
  (Task 4 spec).

---

### Task 1: Spec runner

**Files:**
- Create: `src/server/Tests/Spec.luau`
- Create: `src/server/Tests/Spec.spec.luau`
- Modify: `src/server/Services/DevQaService.luau` (new `"tests"` command)

**Interfaces:**
- Produces: a spec module returns `function(t: Spec.T)`; `T` has `test(name: string, fn: () -> ())`,
  `equal(actual: any, expected: any, label: string?)`, `near(actual: number, expected: number,
  tolerance: number, label: string?)`, `truthy(value: any, label: string?)`.
  `Spec.run(folder: Instance): { passed: number, failed: number, failures: { string } }` requires
  every ModuleScript named `*.spec` under `folder`.
- QA: `AG_DevQA:Invoke("tests")` returns `"<passed> passed, <failed> failed"` plus one line per
  failure.

- [ ] **Step 1: Write `Spec.spec.luau`** with tests `"equal passes on equal values"`,
  `"equal fails on different values"` (wrap a failing `equal` in `pcall` and assert it errored),
  `"near accepts within tolerance"`.
- [ ] **Step 2: Implement `Spec.luau`** (no TestEZ; plain functions that `error` with the label and
  both values on failure; `run` pcalls each test).
- [ ] **Step 3: Add the QA command** `"tests"` calling `Spec.run(script.Parent.Parent.Tests)`.
- [ ] **Step 4: Run** in a rojo-built place in Studio: Server DM,
  `return game.ServerStorage.AG_DevQA:Invoke("tests")` → `"3 passed, 0 failed"`.
- [ ] **Step 5: Commit** `Spec runner for pure logic`.

### Task 2: Clothing items and slots in config

**Files:**
- Modify: `src/shared/Config/Items.luau`
- Modify: `src/shared/Types.luau`
- Create: `src/shared/Config/Wearables.luau`
- Test: `src/server/Tests/Items.spec.luau`

**Interfaces:**
- Produces:
  - `Items.Kind` gains `"Clothing"`. `ItemTemplate` gains `slots: { string }?` (every slot it fills;
    absent means `{ slot }`), `effects: { Effect }?`, `pool: string?` (loot pool: `"Civilian"`,
    `"Military"`, `"Medical"`, `"Cult"`, `"Raider"`), `look: { [string]: string }?` (Appearance
    look slot → style id, e.g. `{ jacket = "QuiltedOlive" }`).
  - `export type Effect = { stat: "armor" | "radResist" | "concealment" | "carry", min: number,
    max: number }` in `Items`.
  - `Items.WEAR_SLOTS = { "Head", "Face", "Mask", "Top", "Outerwear", "Bottom", "Chest", "Holster",
    "Backpack", "Gloves", "Boots" }` and `Items.SLOT_NAMES` (`Mask = "Gas mask"`, `Chest = "Vest"`,
    `Holster = "Belt"`, `Backpack = "Pack"`, others as their id).
  - `Items.slotsOf(template: ItemTemplate): { string }`, `Items.clothingIn(pool: string):
    { ItemTemplate }`.
  - `Types.ItemInstance.issued: boolean?`; `Types.PlayerStats` gains `radResist: number`,
    `concealment: number`.
  - `Config/Wearables`: `KIT: { { item: string, rarity: string?, count: number?, wear: boolean? } }`,
    `RAD_RESIST_CAP = 0.6`, `CONCEALMENT_CAP = 0.5`, `NPC_WEAR_DROP = 0.2`.
- The catalog itself is Task 11; this task adds only `Shirt_Worn` (Top) and `Trousers_Worn`
  (Bottom), Worn-only, no effects, `look` pointing at today's ragged shirt and trousers styles.

- [ ] **Step 1: Write `Items.spec.luau`**: `"slotsOf defaults to the single slot"` (`P9Sidearm` →
  `{ "Sidearm" }`), `"slotsOf returns every slot of a one-piece"` (a test template with
  `slots = { "Top", "Bottom" }`), `"clothingIn filters by pool"`, `"WEAR_SLOTS has eleven entries"`.
- [ ] **Step 2: Run tests** → fail (functions missing).
- [ ] **Step 3: Implement** the types, constants and functions above in the named files.
- [ ] **Step 4: Run tests** → pass. Run `bash scripts/check.sh` → `All checks passed.`
- [ ] **Step 5: Commit** `Clothing item kind and the eleven slots`.

### Task 3: Equipping across slots

**Files:**
- Create: `src/shared/Util/WearSlots.luau`
- Test: `src/server/Tests/WearSlots.spec.luau`
- Modify: `src/server/Services/InventoryService.luau` (`equip`, `handleAction` Unequip,
  `refreshStats`)

**Interfaces:**
- Consumes: `Items.slotsOf` (Task 2).
- Produces: `WearSlots.occupy(equipped: { [string]: string }, instanceId: string, slots:
  { string }): ({ [string]: string }, { string })` returns the new map and the instance ids it
  took off (anything that held any of `slots`, removed from every slot it held).
  `WearSlots.release(equipped, instanceId): { [string]: string }` clears every slot holding it.

- [ ] **Step 1: Write `WearSlots.spec.luau`**: `"occupy fills every slot of a one-piece"`;
  `"occupy takes off a shirt and trousers under coveralls"` (returns both ids, map has coveralls
  under Top and Bottom); `"occupy over a one-piece clears all of its slots"` (a shirt over
  coveralls leaves Bottom empty); `"release clears every slot"`.
- [ ] **Step 2: Run tests** → fail.
- [ ] **Step 3: Implement** `WearSlots.luau`; use it in `InventoryService.equip` and the Unequip
  action (`equipped[template.slot] == item.id` checks become "is this id in any slot");
  `refreshStats` iterates `Items.WEAR_SLOTS` and counts each instance once.
- [ ] **Step 4: Run tests** → pass. Playtest: QA `grant` a test two-slot item, `equip` it over a
  shirt and trousers, `profile` shows both off and the suit in Top and Bottom.
- [ ] **Step 5: Commit** `Multi-slot equipping`.

### Task 4: Clothing rolls and stats

**Files:**
- Modify: `src/shared/Util/ItemRoll.luau`
- Modify: `src/shared/Util/GearStats.luau`
- Test: `src/server/Tests/ItemRoll.spec.luau`, `src/server/Tests/GearStats.spec.luau`

**Interfaces:**
- Produces: `ItemRoll.clothing(template: ItemTemplate, rarityId: string, rng: Random): Roll` —
  `level = 0`, `rolls[effect.stat] = (min + (max - min) * rng:NextNumber()) * rarity.statScale`
  (armor and carry rounded to whole numbers, fractions to 3 places). `ItemRoll.loot` routes
  `Clothing` templates to it, and accepts entries `"Clothing:<pool>"` (random template from
  `Items.clothingIn(pool)`). `Roll.issued: boolean?`.
  `GearStats.compute` sums rolls of `Gear` and `Clothing` items; clamps `radResist` to
  `Wearables.RAD_RESIST_CAP` and `concealment` to `Wearables.CONCEALMENT_CAP`.

- [ ] **Step 1: Write specs**: `"clothing roll scales with rarity"` (same seed, Worn armor <
  HighEnd armor); `"clothing without effects rolls nothing"`; `"loot Clothing:Military picks only
  military clothing"` (seeded, 50 rolls, every pick has `pool == "Military"`);
  `"compute adds clothing armor to the pool"`; `"compute caps concealment and radResist"` (three
  pieces at 0.3 each → 0.5 and 0.6).
- [ ] **Step 2: Run tests** → fail.
- [ ] **Step 3: Implement** as above.
- [ ] **Step 4: Run tests** → pass; `check.sh` passes.
- [ ] **Step 5: Commit** `Clothing rolls, effects and caps`.

### Task 5: Issued items stay issued

**Files:**
- Modify: `src/server/Services/InventoryService.luau` (grant merge, Store, Discard, `toStash`)
- Modify: `src/server/Services/TraderService.luau` (`sell`)
- Modify: `src/server/Services/TradeService.luau` (offer checks)
- Modify: `src/shared/Util/ItemRoll.luau` (the merge rule)
- Test: `src/server/Tests/Stacks.spec.luau`

**Interfaces:**
- Produces: `ItemRoll.canMerge(a: Types.ItemInstance, b: Types.ItemInstance): boolean` (same
  `itemId`, same `issued`, same `contaminated`).

- [ ] **Step 1: Write spec** `"issued and found stacks don't merge"`, `"two found stacks merge"`.
- [ ] **Step 2: Run** → fail. **Step 3: Implement** the rule in `grant`; refuse Store, Discard,
  sell and trade offers of issued items with the notices `"ISSUED KIT CAN'T BE STORED"`,
  `"... DROPPED"`, `"... SOLD"`, `"... TRADED"`.
- [ ] **Step 4: Run tests** → pass. Playtest with QA: grant an issued Filter and a found Filter,
  `profile` lists two stacks; a Store action on the issued one is refused.
- [ ] **Step 5: Commit** `Issued items can't leave you`.

### Task 6: The respawn kit and death

**Files:**
- Modify: `src/server/Services/InventoryService.luau` (replace `grantStarterKit` with
  `ensureIssuedKit(player)`; new `InventoryService.removeIssued(player): number`)
- Modify: `src/server/Services/PvpService.luau` (`settle`: issued items return 0 from the share
  callback, then `removeIssued`)
- Modify: `src/server/Services/RadiationService.luau` (delete the respawn mask and filter grant)
- Modify: `src/server/Services/ExpeditionService.luau`, `src/shared/Config/Expedition.luau` (delete
  the pistol dole)
- Modify: `src/shared/Config/Wearables.luau` (`KIT` values)

**Interfaces:**
- Consumes: `Wearables.KIT`, `ItemRoll.equipment`, `ItemRoll.clothing`, `ItemRoll.stack`,
  `InventoryService.equip`.
- Produces: `ensureIssuedKit(player)`: for each kit entry with no issued instance of that item,
  grant it with `issued = true` (the P9 with `loaded` at a full magazine); equip entries with
  `wear = true` (shirt, trousers, mask) and the P9 into Sidearm when those slots are empty. Runs on
  profile load and on every CharacterAdded.

- [ ] **Step 1: Implement** the above (no pure logic to spec beyond Task 5's rule).
- [ ] **Step 2: Playtest** (Studio, DevRange): deploy → `profile` shows the issued shirt, trousers,
  mask (worn), Filter, P9 (Sidearm); `hurt 999` → the death pile (Workspace drops) holds nothing
  issued and no knife; respawn → the kit is back, still one of each; `leave` then rejoin → no
  second kit. Check the free mask and pistol no longer arrive.
- [ ] **Step 3: `check.sh`**, **Step 4: Commit** `Issued respawn kit; it vanishes on death`.

### Task 7: Concealment and radiation resistance do something

**Files:**
- Modify: `src/shared/Config/Stealth.luau` (`Body.concealment: number`; `read` takes it from the
  `Concealment` attribute; `sightGain` multiplies by `1 - concealment`)
- Modify: `src/server/Services/InventoryService.luau` (`refreshStats` sets the character's
  `Concealment` attribute)
- Modify: `src/server/Services/RadiationService.luau` (dose gain × `1 - stats.radResist`)
- Test: `src/server/Tests/Stealth.spec.luau`

- [ ] **Step 1: Write spec** `"concealment slows sight gain"` (same body and distance, 0.5
  concealment → half the gain of 0) and `"concealment never blocks close notice"` (inside
  `Stealth.CLOSE` the gain is still `CLOSE_GAIN * sight`).
- [ ] **Step 2: Run** → fail. **Step 3: Implement.** **Step 4: Run** → pass.
- [ ] **Step 5: Playtest**: grant a radResist piece (Task 11's OZK, or a test template), stand
  unmasked in DevRange's hot zone, the `RadDose` attribute climbs at roughly `(1 - radResist)` of
  the rate without it.
- [ ] **Step 6: Commit** `Clothing effects: concealment and radiation resistance`.

### Task 8: Dress characters from what they wear

**Files:**
- Modify: `src/shared/Config/GearLooks.luau` (`GearLooks.lookFor(template, rarity): { [string]:
  string }` — gear: today's rarity styles; clothing: `template.look`)
- Modify: `src/server/Services/AppearanceService.luau` (`dress` builds the look from every worn
  item, starting from an empty look, not the saved appearance; redresses on any wear change)
- Modify: `src/shared/Config/Appearance.luau` only if a look slot is missing for Outerwear (use
  `coat` for Outerwear, `jacket` for Top)

- [ ] **Step 1: Implement.** An empty slot shows nothing (bare body or base clothing).
- [ ] **Step 2: Playtest**: equip and unequip a Top, an Outerwear over it and a one-piece; capture
  front and back; the look follows each change on the player and as seen by a second client
  (`-numTestServerPlayersUponStartup 2`).
- [ ] **Step 3: Commit** `Characters wear what they have on`.

### Task 9: Face, skin and hair from the player's avatar

**Files:**
- Create: `src/server/Util/AvatarLook.luau` (`AvatarLook.fetch(userId: number): Body?` with
  `Body = { face: string?, skin: Color3?, hair: { number } }`, from
  `Players:GetHumanoidDescriptionFromUserId` in a pcall, cached per user)
- Modify: `src/server/Services/AppearanceService.luau` (apply the avatar body under the worn look;
  a failed fetch falls back to a plain Roblox face and a mid skin tone)
- Modify: `src/shared/Util/Look.luau` (accept `face`, `skin` and catalog `hair` ids from the body)

- [ ] **Step 1: Implement**; hair through the existing `CatalogHair` path.
- [ ] **Step 2: Playtest** with your own account: the character shows your avatar's face, skin and
  hair; a dynamic head falls back to the classic face.
- [ ] **Step 3: Commit** `Your own face, skin and hair`.

### Task 10: No more customizer picks; save migration

**Files:**
- Modify: `src/server/Services/DataService/Migrations.luau` (v2 → v3)
- Modify: `src/server/Services/DataService/Template.luau` (`seen = {}`, `created = true`)
- Modify: `src/client/Controllers/MainMenuController/init.luau` (drop CUSTOMIZE; PLAY never opens
  the creator)
- Modify: `src/server/Services/AppearanceService.luau` (remove `SaveAppearance` handling; wardrobe
  prompts open the inventory panel)
- Test: `src/server/Tests/Migrations.spec.luau`

**Interfaces:**
- Produces: profile field `seen: { [string]: boolean }` (item ids ever picked up; Task 13 uses it).
  Migration 3: `characters[1].appearance = {}`, `characters[1].created = true`, `seen` = every
  `itemId` in inventory and stash.

- [ ] **Step 1: Write spec** with two fixture profiles (a v2 profile with a saved look and items;
  a fresh v1 profile): after `Migrations.run`, version is 3, appearance empty, created true, seen
  holds exactly the owned item ids.
- [ ] **Step 2: Run** → fail. **Step 3: Implement.** **Step 4: Run** → pass.
- [ ] **Step 5: Playtest**: main menu has no CUSTOMIZE; PLAY deploys straight in; a wardrobe opens
  the inventory.
- [ ] **Step 6: Commit** `Nothing to pick: the customizer is gone`.

### Task 11: The first catalog and where it's found

**Files:**
- Modify: `src/shared/Config/Items.luau` (clothing templates)
- Modify: `src/shared/Config/LootTables.luau` (`HouseWardrobe`, `House`, `Military`, `Medical`,
  `Bunker`, `Shop` gain `Clothing:<pool>` entries)
- Test: `src/server/Tests/Catalog.spec.luau`

**Values:** at least: Head — steel helmet (Military, armor 6-12), ushanka, beanie (Civilian, x3
colours), boonie (Military), hood (Cult); Face — balaclava (Raider, concealment 0.05-0.1), bandana,
gaiter, goggles; Top — wool sweater, field shirt; Outerwear — telogreika (armor 3-6), greatcoat
(armor 4-8), raincoat, OZK rubber suit (Outerwear + Bottom, radResist 0.15-0.3), hazmat suit (Head +
Outerwear + Bottom, radResist 0.3-0.5, Medical), ghillie (Head + Outerwear + Bottom, concealment
0.2-0.35, Military, rare), cult robe (Outerwear + Bottom, Cult); Bottom — padded trousers (armor
2-4), cargo trousers (carry 4-8), work trousers. Looks reuse existing Appearance styles until
plan 3.

- [ ] **Step 1: Write spec** `"every clothing template is valid"`: each has a slot in
  `WEAR_SLOTS`, every `slots` entry valid, every effect stat known with `min <= max`, a `pool`,
  and every `look` style exists in `Config/Appearance`; `"every pool used by a loot table has
  items"`.
- [ ] **Step 2: Run** → fail. **Step 3: Add the catalog and loot entries.** **Step 4: Run** → pass.
- [ ] **Step 5: Playtest**: QA `search` ten wardrobes and five military crates; clothing comes out
  of the right places.
- [ ] **Step 6: Commit** `First wearables catalog`.

### Task 12: NPCs wear items and can drop them

**Files:**
- Modify: `src/shared/Config/Factions.luau` (`wear: { [slot]: { string } }` per faction: item ids
  each slot picks from, with a chance)
- Create: `src/shared/Util/Outfit.luau` (`Outfit.pick(wear, rng: Random): { [string]: string }`
  slot → itemId, honouring one-pieces)
- Modify: `src/server/Services/AiService/NpcFactory.luau` (dress from `Outfit.pick` through
  `GearLooks.lookFor`; store the picks as the `Wearing` attribute, JSON)
- Modify: `src/server/Services/LootService.luau` (on an NPC kill, each worn item drops with
  `Wearables.NPC_WEAR_DROP`, rolled at the table's rarity odds)
- Test: `src/server/Tests/Outfit.spec.luau`

- [ ] **Step 1: Write spec** `"pick never fills a slot twice"` and `"a one-piece blocks the
  slots it covers"` (seeded, 200 picks).
- [ ] **Step 2: Run** → fail. **Step 3: Implement.** **Step 4: Run** → pass.
- [ ] **Step 5: Playtest**: QA `kill` twenty scavengers; some drop pieces they were wearing, and
  the dropped item matches what the body had on.
- [ ] **Step 6: Commit** `NPCs wear items and drop them`.

### Task 13: The inventory shows eleven slots and tags

**Files:**
- Modify: `src/client/Controllers/InventoryController/Panel.luau` (loadout: weapons + the eleven
  wear slots by `Items.SLOT_NAMES`; tags NEW (item id not in `seen`), RARE (Superior and up),
  ISSUED, EVENT (template flag `event = true`, none yet))
- Modify: `src/server/Services/InventoryService.luau` (mark `seen` on grant; send `seen` in the
  snapshot)

- [ ] **Step 1: Implement**, following the roblox-dev:roblox-ui patterns already used by the panel.
- [ ] **Step 2: Playtest**: a first-time pickup shows NEW until the panel is opened once; the
  issued kit shows ISSUED; all eleven slots equip from the panel by mouse, controller and touch.
- [ ] **Step 3: Commit** `Eleven wear slots and item tags in the pack`.

### Task 14: Whole-feature check

- [ ] **Step 1:** `AG_DevQA:Invoke("tests")` → all pass; `bash scripts/check.sh` → passes.
- [ ] **Step 2:** Two-player test (see docs/PROJECT_NOTES.md): one player kills the other in the
  Contested Zone; the loser's pile has their found clothes and gear, nothing issued, no knife; the
  winner can wear what they loot; both see each other dressed correctly.
- [ ] **Step 3:** Update `CHANGELOG.md`, `docs/PROJECT_NOTES.md` (slots, issued kit, QA commands)
  and request review (superpowers:requesting-code-review, roblox-dev:roblox-reviewer).
- [ ] **Step 4:** Commit; finish the branch with superpowers:finishing-a-development-branch.
