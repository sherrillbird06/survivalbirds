# Combat HUD Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a compact combat HUD (reticle, arc hit marker, bottom-right weapon/ammo/health cluster, restyled prompts) that shows only while a weapon is out.

**Architecture:** the HUD's pure maths lives in `shared/Util/CombatHud.luau`, specced from `server/Tests`. The armed readout sits in one CanvasGroup, "Combat", in AG_Hud, and its GroupTransparency follows CombatHud.alpha. The look comes from a StyleSheet, `ReplicatedStorage.HudStyle`, built in code and linked to AG_Hud. The widgets keep HudController's `mount(gui) -> update?` shape.

**Tech Stack:** Luau (strict), Rojo, Roblox UI (CanvasGroup, ViewportFrame, StyleSheet), ProximityPromptService custom prompts.

**Spec:** docs/superpowers/specs/2026-12-10-combat-ui-design.md (Part 1)

## Global Constraints

- Fade in 0.2 s on draw and out 0.6 s on holster. Armed but idle for 6 s dims to 40%. A shot, reload, swing or damage restores 100%.
- Reticle 1 px. Hit marker: four arcs, white on a hit, red on a kill, 1.4× on a headshot. No damage numbers.
- Cluster about 260 × 110 px, bottom right. Health arc 24 ticks, with a thinner stamina arc inside it.
- Prompts show whenever something is in reach, armed or not.
- No HUD at all while unarmed, apart from Notices, DamageFeedback, Radiation and prompts.
- Take feel only from the clips: no copied art, icons or exact layout.
- `bash scripts/check.sh` → "All checks passed". Specs run with `scripts/studio/run_specs.luau` → 0 failed.

## Review Focus

- Dying, or the character respawning, while armed: the HUD must fade, not stick at full.
- Switching weapons straight from gun to knife: the cluster rebuilds its silhouette and drops the ammo text, with no stale gun.
- Armor attributes missing or 0: no glyphs, no errors.
- A gamepad user: the prompt shows the gamepad glyph, not "E".
- Taking damage while holstered must not bring the combat HUD back (damage restores it only while armed).

---

### Task 1: CombatHud maths

**Files:**
- Create: `src/shared/Util/CombatHud.luau`
- Test: `src/server/Tests/CombatHud.spec.luau`

**Interfaces:**
- Produces:
  - `CombatHud.alpha(armed: boolean, sinceChange: number, sinceActivity: number): number`. Returns 0..1 visibility, where sinceChange is the seconds since the last draw or holster.
  - `CombatHud.ticks(value: number, count: number): (number, number)`. Returns whole lit ticks and the partial fill (0..1) of the next.
  - `CombatHud.ammoText(mag: number, reserve: number): (string, string)`.
  - Constants `FADE_IN = 0.2`, `FADE_OUT = 0.6`, `IDLE_AFTER = 6`, `IDLE_ALPHA = 0.4`.

- [ ] **Step 1: Write the failing tests**
  - `alpha(true, 0, 0) == 0`; `alpha(true, 0.1, 0) ≈ 0.5`; `alpha(true, 1, 1) == 1`.
  - `alpha(true, 10, 7) ≈ 0.4` (idle), and the dim eases over 0.5 s: `alpha(true, 10, 6.25)` lies between 0.4 and 1.
  - `alpha(false, 0, 0) == 1` (it fades from full); `alpha(false, 0.3, 0) ≈ 0.5`; `alpha(false, 0.6, 0) == 0`.
  - `ticks(1, 24) == (24, 0)`; `ticks(0, 24) == (0, 0)`; `ticks(0.5, 24) == (12, 0)`; `ticks(0.51, 24)` → 12 and a partial near 0.24; values outside 0..1 clamp.
  - `ammoText(24, 90) == ("24", "/ 90")`; `ammoText(0, 0) == ("0", "/ 0")`.
- [ ] **Step 2: Run the specs** (run_specs.luau in Edit). Expected: CombatHud.spec fails to load (the module is missing).
- [ ] **Step 3: Implement** the functions above, linear in each fade.
- [ ] **Step 4: Run the specs.** Expected: 0 failed.
- [ ] **Step 5: Commit** "Combat HUD: the fade, tick and ammo maths".

### Task 2: The armed layer and its style

**Files:**
- Modify: `src/client/Controllers/HudController/init.luau`
- Create: `src/client/Controllers/HudController/HudStyle.luau` (builds the StyleSheet)

**Interfaces:**
- Consumes: CombatHud.alpha; `WeaponController.getEquipped()`, `.EquippedChanged`, `.getLastActivity()`; Humanoid.HealthChanged.
- Produces: a widget shape for the armed widgets, `{ mount: (gui: ScreenGui, combat: CanvasGroup) -> Update? }` (a list `COMBAT_WIDGETS` beside `WIDGETS`). Also the StyleSheet tags `.Hud`, `.HudBig`, `.HudSmall`, `.HudRule`, `.HudBacking`.

- [ ] **Step 1:** HudStyle.build() makes a StyleSheet named "HudStyle" in ReplicatedStorage (it reuses one if present).
  - Rules: TextLabel `.Hud` uses the font RobotoCondensed, white, a thin text stroke, and no background. `.HudBig` is 30 px bold, `.HudSmall` 14 px. Frame `.HudRule` is white, 1 px, transparency 0.3. Frame `.HudBacking` is black at transparency 0.55.
  - A StyleLink in AG_Hud points at it.
- [ ] **Step 2:** In HudController, add CanvasGroup "Combat" (full screen, no input). Each frame, GroupTransparency = 1 - CombatHud.alpha(...).
  - Track the time of the last change from EquippedChanged.
  - Activity is the larger of `getLastActivity()` and the last time health fell while armed.
  - On CharacterAdded, armed becomes false and the change time is now.
- [ ] **Step 3:** Run check.sh. Expected: All checks passed.
- [ ] **Step 4:** Look in Play: with Map.AREA "Hub", equip from QA, and print the Combat GroupTransparency while drawn, then 7 s idle, then holstered. Expected: about 0, about 0.6, then 1.
- [ ] **Step 5: Commit** "Combat HUD: an armed layer that fades in, dims and goes".

### Task 3: Reticle and arc hit marker

**Files:**
- Modify: `src/client/Controllers/HudController/Crosshair.luau`, `HitFeedback.luau`

- [ ] **Step 1:** Crosshair mounts into `combat`.
  - The circle is 1 px with UIStroke, transparency 0.25, radius from spread as now.
  - A melee weapon shows a 3 px dot instead.
  - It hides while aiming with iron sights, as now.
- [ ] **Step 2:** HitFeedback mounts into `combat`.
  - Replace the X with four 90°-spaced arc segments: each a 10 × 2 px frame in a rotated holder at 45°, 135°, 225° and 315°, 14 px from the centre.
  - White on a hit, red on a kill, 1.4× on a headshot. It flashes and fades over 0.25 s.
  - Keep the player-kill popup, in `.Hud` type.
- [ ] **Step 3:** check.sh, then in Play at the range, shoot a dummy (DevRangeService). Capture at the hit. Expected: four arcs round a thin circle.
- [ ] **Step 4: Commit** "Combat HUD: thin reticle and arc hit marker".

### Task 4: The bottom-right cluster

**Files:**
- Create: `src/client/Controllers/HudController/CombatCluster.luau`
- Create: `assets/textures/build_hud_glyphs.py` → `assets/textures/hud/Glyph_Helmet.png`, `Glyph_Vest.png`
- Modify: `src/shared/Config/Theme.luau` (glyph asset ids)

**Interfaces:**
- Consumes: CombatHud.ticks/ammoText; WeaponController.getAmmo/getReloadProgress/getEquipped; MovementController.getStamina(); the character attributes Armor/MaxArmor; the Helmet/Vest worn attributes (read from AppearanceService; if gear exposes none, glyphs key off Armor > 0 for the vest only — ledger the ruling).

- [ ] **Step 1:** A Python script draws two 64 px white glyphs (a helmet profile and a vest) on transparent backgrounds. Upload them with upload_image and put the ids in Theme.HUD_GLYPHS.
- [ ] **Step 2:** CombatCluster.mount(gui, combat) builds a 260 × 110 frame anchored bottom-right (24 px margin) with:
  - a ViewportFrame of the held Tool's BaseParts, cloned, white, Ambient white and LightColor black (a flat silhouette), refit on EquippedChanged;
  - the `.HudBig` mag and `.HudSmall` reserve, hidden for melee;
  - a `.HudRule` reload bar;
  - two arcs of tick frames, health with 24 outer ticks of 6 × 2 px and stamina with 24 inner ticks of 4 × 1 px, over a 70° sweep on the cluster's left; lit ticks are white, unlit ones at transparency 0.8, and the partial tick is shown by transparency; health ticks below 25% turn Theme.DANGER;
  - the glyphs, dim (0.6) as armor wears.
- [ ] **Step 3:** check.sh, then in Play: draw a rifle and capture the cluster; switch to the knife (no ammo, silhouette changes); take damage (health ticks drop).
- [ ] **Step 4: Commit** "Combat HUD: weapon, ammo and health cluster".

### Task 5: Prompts

**Files:**
- Create: `src/client/Controllers/HudController/Prompts.luau` (mounted in WIDGETS, not COMBAT_WIDGETS)
- Modify: the server code that makes ProximityPrompts, to set `Style = Custom` (grep `Instance.new("ProximityPrompt")`); or set it client-side on PromptShown if the server sets nothing else (ledger which).

- [ ] **Step 1:** On ProximityPromptService.PromptShown, build a BillboardGui for the prompt:
  - a 22 px key box with a `.HudRule` outline and the key (GetStringForKeyCode, or the gamepad image when PreferredInput is Gamepad);
  - the ActionText in `.Hud`, 16 px, on `.HudBacking`;
  - a hold fill on the key box;
  - removal on PromptHidden.
  GuardController's existing PromptShown handler stays; check that it doesn't clash.
- [ ] **Step 2:** check.sh, then in Play: walk to a loot crate unarmed and capture. Expected: the new prompt and no other HUD.
- [ ] **Step 3: Commit** "Combat HUD: the new prompts".

### Task 6: Milestone look and release note

- [ ] **Step 1:** Capture in Play, in game lighting, for each of these: unarmed exploring (no HUD), rifle drawn and firing at the range, knife drawn, idle 7 s, a crate's prompt. Compare against the clips for feel. Fix what doesn't read.
- [ ] **Step 2:** Run the full specs and check.sh. Expected: 0 failed / All checks passed.
- [ ] **Step 3:** Update HudController's header comment (the no-HUD note is now "no HUD while unarmed"). Commit "Combat HUD: shown only with a weapon out".
