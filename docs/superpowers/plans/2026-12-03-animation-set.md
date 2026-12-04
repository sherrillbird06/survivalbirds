# Animation Set Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Authored, full-body animations for melee combat in the owner's reference style (M1s, crits, block, parry, recoil), plus draws, the watch check, gas mask on and off, and run and crouch-walk loops.

**Architecture:** Clips are authored in Blender on the game's R15 rig (new `body_lib.py` adds the torso, head and legs to the existing arm solver), exported as JSON, built into KeyframeSequences in Studio by a durable converter, uploaded through Open Cloud and played by ClipController (one-shots) and a new GaitController (loops). Each clip name owns body regions (Config/Clips); Util/Pose fades its own work out on exactly the regions the playing clips own, and keeps aim pitch on top.

**Tech Stack:** Luau (strict, Rojo), Blender 5.2 Python (`bpy`, `mathutils`), Roblox Studio MCP (`execute_luau`, `open_cloud_invoke`), local servers on 8767 (repo files) and 8766 (rbxm receiver).

**Spec:** docs/superpowers/specs/2026-12-03-animation-set-design.md (approved 2026-12-03: "Approve, build it")

## Global Constraints

- No timing or balance changes: Guard PARRY_WINDOW 0.22, PARRY_STUN 1.1, BREAK_STUN as is; swings 60/rpm (Knife 140, ScrapMachete 105, PipeClub 78); crits 1.0 / 1.1 / 1.3 s with windups 0.45 / 0.5 / 0.6; Melee.STRIKE_AT 0.42; DrawSheath 0.42 s, DrawBack 0.5 s.
- The idle holds (Config/WeaponHolds) stay as they are. Every clip starts and ends on Util/Pose's armed stance for its weapon.
- The reference is for movement feel only: no assets, VFX or look copied from it. No gore.
- Rig: the default R15 from `Players:CreateHumanoidModelFromDescription` (anim_lib.JOINTS). Melee clips 60 fps, everything else 30 fps.
- Animation names: `AG_Clip_<set>_<clip>` where `<set>` is a weapon id or `Body`.
- Uploads only through Open Cloud `POST /assets/v1/assets` (assetType Animation, creator userId 1790650327) from the cloud place session. Never the Marketplace, never Robux. The test game is published once, at the end.
- Commits: `git -c user.name=sherrillbird06 -c user.email=sherrillbird06@gmail.com commit`, messages end `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Branch `clothing-loading-melee`.
- Before every commit: `stylua src/` then `bash scripts/check.sh` (PATH includes /c/Users/Cool9/AppData/Local/Temp/rbxt/bin); after adding files `rojo sourcemap default.project.json -o sourcemap.json`.
- Specs run in the local specs.rbxl Edit DM: sync.luau then run_specs.luau through `http://127.0.0.1:8767/scripts/studio/`. Today: 121 passed, 0 failed.

## Review Focus

1. **Another player watching.** Remote clients see the tracks by name and their Util/Pose must yield the same regions, or the clip and the gait fight. Expect the step-in and twist on other players too. (Task 1 tests ownership from names alone; Task 7 checks a second client in play.)
2. **Swinging while moving.** A swing owns the stance only while standing still; on the move the gait keeps the legs, so no foot-sliding step-in. (Task 1 Pose test.)
3. **Interrupted clips.** Unequip, a new swing, a parry, death or respawn mid-clip leaves no stuck region: stopped tracks drop to weight 0 and ownership follows. (Task 1 ownership test with a weight-0 track; Task 4 stop rules.)
4. **Watch or mask with a gun out.** Only the left arm is taken; the gun stays in the right hand's hold. (Task 1 Pose test; Task 5 one-hand mask variants.)
5. **Run loop speed.** The loop's playback follows real ground speed (aiming, injuries and stamina change it), so feet don't skate. (Task 6 pure speed function test.)

---

### Task 1: Region ownership in Config/Clips and Util/Pose

**Files:**
- Modify: `src/shared/Config/Clips.luau` (types, OWNS, PRIORITY_OF, BODY set, `ownership`, `ownedBy`; `weightOf` removed)
- Modify: `src/shared/Util/Pose.luau` (Input.clip becomes `Clips.Owned?`; yields per region)
- Modify: `src/client/Controllers/PoseController.luau:124-167` (passes `Clips.ownedBy(animator)`)
- Test: `src/server/Tests/ClipOwnership.spec.luau` (new)

**Interfaces:**
- Produces:
  - `export type Region = "leftArm" | "rightArm" | "waist" | "stance" | "gait"`
  - `export type Owned = { leftArm: number, rightArm: number, waist: number, stance: number, gait: number }` (each 0..1)
  - `Clips.OWNS: { [string]: { Region } }` keyed by clip name (the part after the set). Swing1-4, Critical, Block, Parry, Deflect, Blocked, Recoil: both arms, waist, stance. Reload, Clear, Fire, FireAim, Draw: both arms. WatchRaise, WatchHold, WatchLower, MaskOnOneHand, MaskOffOneHand: leftArm. MaskOn, MaskOff: both arms. Run, CrouchWalk: both arms, waist, gait. RunLegs, CrouchWalkLegs: waist, gait.
  - `Clips.PRIORITY_OF: { [string]: Enum.AnimationPriority }`: Run*, CrouchWalk* Movement; Watch*, Mask* Action; Blocked, Recoil Action3; everything else Action2 (`Clips.PRIORITY`).
  - `Clips.LOOPED: { [string]: boolean }`: Block, WatchHold, Run, RunLegs, CrouchWalk, CrouchWalkLegs.
  - `Clips.BODY: Set`-like table of non-weapon clip ids (empty strings until uploaded), names: WatchRaise, WatchHold, WatchLower, MaskOn, MaskOff, MaskOnOneHand, MaskOffOneHand, Run, RunLegs, CrouchWalk, CrouchWalkLegs.
  - `Set` gains `Draw, Block, Parry, Deflect, Blocked, Recoil: string?`.
  - `Clips.clipNameOf(animationName: string): string?` (the `<clip>` of `AG_Clip_<set>_<clip>`, nil for other names).
  - `Clips.ownership(entries: { { name: string, weight: number } }): Owned` (pure; max weight per region over entries).
  - `Clips.ownedBy(animator: Animator?): Owned` (reads playing tracks' Animation.Name and WeightCurrent into `ownership`).
  - `Clips.NONE: Owned` (all zero, frozen).
  - Pose: `Input.clip: Clips.Owned?`.

- [ ] **Step 1: Write the failing spec** `ClipOwnership.spec.luau`:
  - `"a clip owns the regions its name says"`: `Clips.ownership({{name="AG_Clip_Knife_Swing2", weight=0.6}})` gives leftArm, rightArm, waist, stance = 0.6 and gait = 0.
  - `"the watch takes only the left arm"`: `AG_Clip_Body_WatchHold` at 1 gives leftArm 1, rightArm 0.
  - `"a stopped track owns nothing"`: weight 0 entries give `Clips.NONE` values; names without the prefix (`"WalkAnim"`) are ignored.
  - `"the strongest track wins a region"`: Run at 0.3 and Swing1 at 0.8 give waist 0.8, gait 0.3, stance 0.8.
  - `"every clip name has regions and a priority"`: for every key of every `Clips.WEAPONS[id]` and of `Clips.BODY`, `Clips.OWNS[key]` is non-empty and `Clips.PRIORITY_OF[key] or Clips.PRIORITY` is an `EnumItem`.
  - Pose rig tests (build an R15 rig as MeleeWeapons.spec does, anchored root at y=500; the "Animator value" is simulated by writing `LeftHip.Transform = CFrame.Angles(0.5, 0, 0)` before each `apply`, after `remove`):
    - `"an owned stance is left to the clip while standing"`: Knife tool in hand, `clip = {stance=1, waist=1, leftArm=1, rightArm=1, gait=0}`, 90 frames; LeftHip.Transform equals the written value within 1e-3.
    - `"an unowned stance is the layer's"`: same with `clip = Clips.NONE`; LeftHip.Transform differs by more than 0.05 rad (the soft knees).
    - `"on the move the gait keeps the legs even under a swing"`: root `AssemblyLinearVelocity = Vector3.new(0, 0, -20)`, `clip = {stance=1, ...}`, 120 frames; LeftHip differs from the written value by more than 0.05 rad.
    - `"the gait clip takes the legs on the move"`: as above with `gait=1`; LeftHip equals the written value within 1e-3.
    - `"the watch clip leaves the gun hold alone"`: Knife in hand, `clip = {leftArm=1}`; the RightShoulder Transform matches the no-clip run's within 1e-3.

- [ ] **Step 2: Run specs; expect FAIL** (`Clips.ownership` is nil; `clip` is a number in Pose).

- [ ] **Step 3: Implement Config/Clips** as in Interfaces. `ownedBy` replaces `weightOf`; grep and update every caller.

- [ ] **Step 4: Implement Pose yields.** In `apply`, read `local owned = input.clip or Clips.NONE`, then:
  - `ownRight = 1 - owned.rightArm`, `ownLeft = 1 - owned.leftArm`; holdWeapon takes both and uses ownRight for the right arm and recoil kick, ownLeft for the left; `lookBody` uses `max(rightArm, leftArm)` where it used the old clip weight; the reload spring uses ownRight.
  - `legYield = max(owned.gait, owned.stance * (1 - g))` where g is the gait spring's value.
  - Gait `setAbsolute` on Root and the legs: alpha `g * (1 - legYield)`. Waist and Neck gait `setAbsolute`: alpha `g * (1 - owned.waist)` for Waist, unchanged for Neck.
  - The Root `set` offset: `offset:Lerp(CFrame.identity, legYield)`. The leg `set` offsets (crouch, soft knees, lean bend): the same Lerp.
  - The Waist `set` offset: keep `look * lookBody` pitch whole; Lerp the rest toward identity by `owned.waist`.
  - Melee keyed `set("Waist")` and `set("Root")` in holdWeapon: scaled by `1 - owned.waist` and `1 - legYield`.
  - Free-arm swing, prone arms, bare-hand guard: alphas times the side's own. Watch procedural: blendIn times ownLeft. Action arms (`poseArm(side, ..., weight)`): weight times that side's own. Action waist and neck `set`: times `1 - owned.waist` for the waist only.
- [ ] **Step 5: PoseController** passes `clip = Clips.ownedBy(animator)` for the local and remote rigs.
- [ ] **Step 6: Run specs; expect all pass** (121 old + the new ones).
- [ ] **Step 7: Commit** `Clips own body regions; the pose layer yields exactly those`.

### Task 2: Full-body authoring and the durable converter

**Files:**
- Create: `assets/blender/scripts/body_lib.py`
- Modify: `assets/blender/scripts/anim_lib.py` (leg and neck joints, sizes; POSE_OF_JOINT for Root, Waist, Neck, hips, knees, ankles; `write_clip` writes `loop` and `priority`)
- Modify: `assets/blender/scripts/clip_holds.py` (CAPTURED stances for Knife, ScrapMachete, PipeClub with legs)
- Modify: `assets/blender/scripts/clip_preview.py` (legs, pelvis and torso posed per frame when the clip has them)
- Modify: `assets/blender/scripts/build_weapon_clips.py` (CLIPS list takes the new modules)
- Create: `scripts/studio/build_clips.luau` (the converter, durable)
- Create: `scripts/studio/capture_stance.luau` (prints the rig's leg joints and Pose's armed stance per melee weapon as JSON)

**Interfaces:**
- Consumes: Task 1 region names (`body_lib` writes `regions` into the JSON for information only; Config/Clips is the authority).
- Produces:
  - `anim_lib.JOINTS` adds Neck (exists), LeftHip, LeftKnee, LeftAnkle, RightHip, RightKnee, RightAnkle with C0/C1 positions captured by `capture_stance.luau`; `SIZES` adds the leg parts.
  - `body_lib.Stance(weapon_id)`: the captured Root, Waist and leg transforms Util/Pose draws with that weapon out, standing still, look level.
  - `body_lib.BodyClip(name, weapon_id, duration, keys, markers, loop=False, priority="Action2", fps=60)` where `keys` is a dict of tracks over phase 0..1: `root` (CFrame offset from the stance's Root, translation and rotation), `waist` (rotation offset from the stance's Waist), `neck` (rotation), `feet` (`{"Left": Path, "Right": Path}` of foot positions in the stance's LowerTorso-at-rest space, solved by 2-bone IK with the knee pole forward), `blade` (a `knife_clips.Path` of the weapon frame in the stance's root-aligned chest frame: the frame Util/Pose's aimFrame gives at rest), `left` (a hand target track, or None for the loose fist) with a weight track. `sample(t)` returns (poses for every joint it keys, weapon frame in UpperTorso space, {}).
  - Arms are solved against the clip's own UpperTorso at that moment: `ut = stance.root_rel @ root(t) @ waist(t)` so the torso's twist carries the blade.
  - JSON gains `"loop": bool`, `"priority": "<EnumItem name>"`, `"regions": [...]`.
  - `scripts/studio/build_clips.luau`: run with `_G.AG_CLIPS = {"Knife_Swing1", ...}` set first; for each, GETs `assets/animations/<name>.json`, builds a KeyframeSequence (Loop and Priority from the JSON; PARENT map adds Head←UpperTorso, LeftUpperLeg/RightUpperLeg←LowerTorso, LeftLowerLeg←LeftUpperLeg, LeftFoot←LeftLowerLeg and the right side; linear easing; KeyframeMarkers at the nearest keyframe), serializes it and POSTs it to `http://127.0.0.1:8766/<name>.rbxm`; returns one line per clip with its keyframe count and end time.

- [ ] **Step 1: Capture.** Run `capture_stance.luau` in the specs.rbxl Edit DM (it builds the default rig, runs Pose 90 frames per melee weapon like MeleeWeapons.spec, and prints JSON). Paste the joints into `anim_lib.JOINTS`/`SIZES` and the stances into `clip_holds.CAPTURED`.
- [ ] **Step 2: Write the failing check** `body_lib.py check` (run headless: `blender -b --factory-startup --python assets/blender/scripts/body_lib.py -- check`):
  - every melee weapon's BodyClip with all-rest keys samples, at t=0 and t=end, the captured Root, Waist and leg transforms and the captured arm hold within 0.01 per matrix element;
  - the leg IK reaches a foot target 0.4 studs forward of rest within 0.02 studs;
  - prints `BODY CHECK ok` and exits 0, or prints the worst error and exits 1.
- [ ] **Step 3: Run it; expect FAIL** (module missing).
- [ ] **Step 4: Implement** `body_lib.py`, the anim_lib additions and the preview's legs. One line of guidance: foot targets are in the LowerTorso-at-rest space so a planted foot stays planted while the pelvis moves.
- [ ] **Step 5: Run the check; expect `BODY CHECK ok`.** Render one all-rest preview per weapon and look at it: the figure must stand in the game's armed stance.
- [ ] **Step 6: Converter check.** Export a one-key test clip, run `build_clips.luau` on it, and confirm the receiver got an rbxm with poses for Head and all six leg parts. Delete the test clip.
- [ ] **Step 7: Commit** `Full-body clip authoring: torso, legs and a durable Studio converter`.

### Task 3: M1s and crits in the reference's style

**Files:**
- Create: `assets/blender/scripts/combat_clips.py` (Swing1-4 and Critical for Knife, ScrapMachete, PipeClub as BodyClips)
- Modify: `assets/blender/scripts/build_weapon_clips.py` (CLIPS uses combat_clips instead of knife_clips/melee_clips CLIPS; those modules stay for their holds and Path)
- Modify: `src/shared/Config/Clips.luau` (14 new ids)
- Create: `assets/animations/{Knife,ScrapMachete,PipeClub}_{Swing1..4,Critical}.{json,rbxm}` (replacing the arm-only ones)
- Test: `src/server/Tests/MeleeWeapons.spec.luau` (existing id test covers presence; add the regions check below)

**Interfaces:**
- Consumes: `body_lib.BodyClip`, `body_lib.Stance` (Task 2); `Clips.OWNS` (Task 1).
- Produces: the clip ids in `Clips.WEAPONS[weapon]`.

The moves (phase 0..1 of the swing; the blade crosses the chest at 0.42, `Strike` marker there; crits keep their existing `Tell` and `Strike` marker times from knife_clips/melee_clips):
- Wind-up 0 to ~0.25 ("out" ease): short, the blade drawn back, weight shifting onto the back foot, the waist coiling 25-35 degrees away.
- Strike ~0.25 to ~0.55 ("in" then linear): the blade sweeps the whole width of the body at full arm reach; the waist unwinds through the cut to 35-45 degrees the other way; the lead (left) foot steps in 0.4-0.6 studs and the knees bend; the root drops 0.15-0.25 and leans 8-12 degrees into it; the free arm is flung out the other way.
- Follow-through ~0.55 to ~0.75: the blade ends low and wide by the opposite hip, near flat.
- Recovery to 1.0: back to the stance.
- Order: Swing1 forehand across (right to left), Swing2 backhand rising (low left to high right), Swing3 diagonal chop (high right to low left), Swing4 (knife and machete) lunging thrust with the longest step-in. The club has Swing1-3 only.
- Weight: the knife's arcs tighter and its step 0.4; the machete as the reference; the club's wind-up longer (to ~0.32), its arcs wider and its follow-through carried further.
- Critical: the coil held through the tell (blade cocked high behind the right shoulder, the body crouched 0.3 and turned away 40 degrees), then a long lunge (lead foot 0.9-1.1 studs) and one big low sweep ending deep in the lunge at the Strike marker, then recovery.

- [ ] **Step 1: Failing spec** in MeleeWeapons.spec: `"every melee move owns the body"`: for each blade and each of its moves' clip names, `Clips.OWNS[name]` contains "stance" and "waist". Run; expect FAIL only if Task 1 left these out (otherwise it passes: record that it pins Task 1's table).
- [ ] **Step 2: Author** combat_clips.py; render previews (`build_weapon_clips.py -- . preview <Weapon>_`) and compare each sheet with the reference frames in the scratchpad (`watch-ref/crop/c_01.jpg`, `c_02.jpg`, `c_06.jpg`): same arc, twist, step-in and follow-through. Iterate until they read the same.
- [ ] **Step 3: Export** (`-- . export <Weapon>_`), build with `build_clips.luau`, move the rbxm files into assets/animations, upload all 14 through Open Cloud, poll each operation for its assetId, write the ids into Config/Clips.
- [ ] **Step 4: Run specs; expect all pass.**
- [ ] **Step 5: Play-check** (Hub light play test): draw each weapon, M1 four times and crit once; capture the wind-up, strike and follow-through frames (Action4 freeze trick). Standing still shows the step-in; walking shows the gait legs under the swing.
- [ ] **Step 6: Commit** `M1s and crits remade full-body in the owner's reference style`.

### Task 4: Block, parry, deflect, blocked and recoil

**Files:**
- Create: `assets/blender/scripts/guard_clips.py`
- Modify: `assets/blender/scripts/build_weapon_clips.py`
- Modify: `src/shared/Config/Clips.luau` (15 ids; `Clips.TIMES`)
- Modify: `src/client/Controllers/ClipController.luau` (guard triggers; looped tracks; body set loading)
- Test: `src/server/Tests/ClipOwnership.spec.luau`

**Interfaces:**
- Consumes: Task 1 (`OWNS`, `LOOPED`, `PRIORITY_OF`), Task 2 (`BodyClip`), `GuardController.isRaised()`, `GuardController.Result` (BindableEvent firing "Parried" / "Blocked" / "Broken" for the local character), the character's `StunnedUntil` attribute (server time).
- Produces: `Clips.TIMES = { Parry = 0.35, Deflect = 0.3, Blocked = 0.3, Recoil = Guard.PARRY_STUN }` (seconds each one-shot is authored for).

The clips (per weapon, same keys solved for each weapon's grip):
- Block (looped, 2 s): blade raised across the face on a diagonal, tip up and over the left shoulder, weapon arm high, left forearm braced behind the flat; a small breathing sway.
- Parry (0.35 s, plays when the guard goes up): the blade snaps out across the line by 0.1, holds through 0.22, settles into the Block pose by 0.35; Block loop starts as it ends.
- Deflect (0.3 s, a guard of yours parried a hit): a sharp outward beat of the blade and a half-step plant, back to Block.
- Blocked (0.3 s, a hit landed on your block): shoved back 0.2-0.3 studs at the root, the guard pressed toward the face, recovering to Block.
- Recoil (authored 1.1 s, fitted to the stun left): the weapon arm thrown up and back past the head, the chest arched 15-20 degrees, a stagger step back, recovering to the stance.

ClipController rules:
- Guard goes up (isRaised false→true, polled on RenderStepped): play Parry, then Block (looped) at Parry's end if still raised.
- Guard goes down: stop Parry, Block, Deflect and Blocked with FADE_OUT.
- `Result` "Parried" → Deflect; "Blocked" → Blocked. Both return to Block when they end if raised.
- `StunnedUntil` rises on the local character → stop the guard clips and any swing, play Recoil fitted to `StunnedUntil - workspace:GetServerTimeNow()` (minimum 0.4 s).
- Unequip, a new weapon, death and CharacterAdded stop everything (existing `unload` plus the body set).

- [ ] **Step 1: Failing spec** `"every melee weapon has its guard clips"`: for each blade, `Clips.get(id)` has Block, Parry, Deflect, Blocked and Recoil as `rbxassetid://%d+`; `Clips.LOOPED.Block` is true and `Clips.LOOPED.Parry` is not; `Clips.TIMES.Recoil == Guard.PARRY_STUN`. Run; expect FAIL.
- [ ] **Step 2: Author, preview against the reference frames (`watch-ref/crop/c_04.jpg`, `c_06.jpg`, `c_09.jpg`), export, build, upload, write ids.**
- [ ] **Step 3: ClipController** triggers as above.
- [ ] **Step 4: Run specs; expect all pass.**
- [ ] **Step 5: Play-check:** raise and hold the guard, take a hit from the QA dummy (AG_DevQA), get parried by it; capture each.
- [ ] **Step 6: Commit** `Block, parry, deflect, blocked and recoil clips for every melee weapon`.

### Task 5: Draws, the watch check and the gas mask

**Files:**
- Create: `assets/blender/scripts/action_clips.py`
- Modify: `assets/blender/scripts/build_weapon_clips.py`
- Modify: `src/shared/Config/Clips.luau` (Draw ids for the three blades; BODY ids for Watch* and Mask*)
- Modify: `src/shared/Config/Masks.luau` (`SWAP_AT = 0.45`)
- Modify: `src/server/Services/AppearanceService.luau` (a mask change sets `MaskSwap` = "On" | "Off" and `MaskSwapAt` = server time on the character at once, and redresses `Masks.SWAP_AT` seconds later; any other gear redresses as now; a respawn's issued mask doesn't animate)
- Modify: `src/client/Controllers/ClipController.luau` (draw, watch and mask triggers)
- Test: `src/server/Tests/ClipOwnership.spec.luau`, `src/server/Tests/Masks.spec.luau`

**Interfaces:**
- Consumes: `WatchController.isRaised()`, `WeaponController.EquippedChanged`, `Melee.setFor(id).sling` (the holster frame the draw starts from), Actions DrawSheath (0.42) and DrawBack (0.5).
- Produces: character attributes `MaskSwap: "On" | "Off"` and `MaskSwapAt: number`.

The clips:
- Draw (Knife and ScrapMachete 0.42 s from the sheath, PipeClub 0.5 s off the back): the hand starts on the weapon at its holster frame, pulls it free along the holster's axis, a short flourish, and ends on the hold. Owns the arms only.
- WatchRaise (0.44 s): left wrist up and turned so the face looks at the eyes, the head tipping down 18 and turning 14 degrees; WatchHold (looped, 3 s): held with the breath; WatchLower (0.26 s): back down.
- MaskOn (1.2 s): both hands up with the mask, onto the face at 0.6 (the `Swap` marker, `SWAP_AT` plus the 0.15 s redress coalesce), straps pulled back over the head, hands down. MaskOff (1.0 s): hands to the straps, off the face at 0.6, down. The OneHand variants do the same with the left hand alone.

ClipController rules:
- EquippedChanged to a blade with a Draw clip: play Draw fitted to its action's duration.
- Watch raised edge: WatchRaise, then WatchHold at its end while raised; lowered edge: stop both, play WatchLower.
- `MaskSwapAt` changes on the local character: play MaskOn or MaskOff by `MaskSwap`, the OneHand variant when a weapon is in hand.

- [ ] **Step 1: Failing specs:** `"every blade draws with its own clip"` (Draw ids present for the three blades); `"the watch and the mask have their clips"` (WatchRaise, WatchHold, WatchLower, MaskOn, MaskOff, MaskOnOneHand, MaskOffOneHand ids in `Clips.BODY`; `Clips.LOOPED.WatchHold`); in Masks.spec `"a mask goes on with the hands"`: `Masks.SWAP_AT` is between 0.3 and 0.7. Run; expect FAIL.
- [ ] **Step 2: Author, preview, export, build, upload, write ids.**
- [ ] **Step 3: AppearanceService and ClipController** as above.
- [ ] **Step 4: Run specs; expect all pass.**
- [ ] **Step 5: Play-check:** draw each blade; hold and tap the watch key with and without a gun; equip and unequip a mask with and without a weapon (the mask appears as the hands reach the face).
- [ ] **Step 6: Commit** `Draws, the watch check and the gas mask on and off, authored`.

### Task 6: Run and crouch-walk loops

**Files:**
- Create: `assets/blender/scripts/gait_clips.py`
- Create: `src/client/Controllers/GaitController.luau`
- Modify: `src/shared/Config/Clips.luau` (Run, RunLegs, CrouchWalk, CrouchWalkLegs ids; `Clips.GAIT`)
- Modify: `assets/blender/scripts/build_weapon_clips.py`
- Test: `src/server/Tests/ClipOwnership.spec.luau`

**Interfaces:**
- Consumes: `MovementController.getState()`, `MovementController.getStance()`, `WeaponController.getEquipped()`, Config/Movement SPEED (Sprint 21, Crouch 7) and GAIT (runStride 7, stride 4.4, crouchScale 0.6).
- Produces:
  - `Clips.GAIT = { Run = { speed = 21, cycle = 2 * 7 / 21 }, CrouchWalk = { speed = 7, cycle = 2 * 4.4 * 0.6 / 7 } }`.
  - `Clips.gaitSpeed(clip: "Run" | "CrouchWalk", groundSpeed: number): number` (pure: playback speed, `groundSpeed / Clips.GAIT[clip].speed`, clamped 0.4..1.6).

The loops: Run (whole body: forward lean 12-15 degrees, a high knee drive, the arms pumping, the torso counter-twisting the stride); RunLegs (the same with no arm keys); CrouchWalk (deep knees, short heel-to-toe steps, a hunched back matching Util/Pose's crouch drop and lean so it fades in without a pop); CrouchWalkLegs (no arm keys). Each loop's first and last frames are the same pose.

GaitController (priority after MovementController): every RenderStepped on the local character, choose Run when sprinting and moving forward faster than 8 studs/s on the ground, CrouchWalk when crouched and moving faster than 1.5 studs/s with the heading within 60 degrees of forward, else none; the Legs variant when a weapon is in hand; fade 0.2 s between; `AdjustSpeed(Clips.gaitSpeed(clip, speed))` each frame.

- [ ] **Step 1: Failing spec** `"a gait loop plays at the speed the body moves"`: `Clips.gaitSpeed("Run", 21) == 1`, `Clips.gaitSpeed("Run", 10.5) == 0.5`, `Clips.gaitSpeed("CrouchWalk", 30) == 1.6`, `Clips.gaitSpeed("CrouchWalk", 0) == 0.4`; gait ids present; `Clips.LOOPED.Run`. Run; expect FAIL.
- [ ] **Step 2: Author, preview, export, build, upload, write ids.**
- [ ] **Step 3: GaitController** as above; `rojo sourcemap`.
- [ ] **Step 4: Run specs; expect all pass.**
- [ ] **Step 5: Play-check:** sprint, sprint with each weapon class, crouch-walk forward and sideways (sideways stays procedural), aim while running (slower loop).
- [ ] **Step 6: Commit** `Run and crouch-walk loops`.

### Task 7: Review, version and publish

- [ ] **Step 1:** Whole-branch review (superpowers:requesting-code-review on the most capable model) with this plan's Review Focus; fix Critical and Important findings test-first.
- [ ] **Step 2:** Two-client Studio test (Clients and Servers, 2 players): each player sees the other's swing, guard, recoil and run clips, with Pose yielding (Review Focus 1).
- [ ] **Step 3:** Version bump and changelog line in Config/Game; full specs and checks.
- [ ] **Step 4:** Publish to the private "Aftergrowth test" game, push, ff-merge the branch (superpowers:finishing-a-development-branch).
