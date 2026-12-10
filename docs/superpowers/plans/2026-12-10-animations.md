# Animations (Combat Part 3) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sounds that play from the clips' own markers; authored draws and holsters for the guns;
the K-91's full clip set; vault and mantle clips; and the melee checked against the owner's
reference.

**Architecture:**
- Clips come from the existing Blender pipeline: `assets/blender/scripts/*.py` (anim_lib and
  body_lib solve to Util/Pose's hold) → `assets/animations/<clip>.json` →
  `scripts/studio/build_clips.luau` (KeyframeSequence `.rbxm`) → Open Cloud upload →
  `Config/Clips` ids.
- Pure rules live in `shared/Util/ClipSounds.luau` and `shared/Util/Holster.luau`, with specs.
  Controllers and services only wire them.

**Tech Stack:** Luau strict, Rojo, Blender 5.2 (bpy, headless `-b --factory-startup`), Studio specs (Spec.T).

**Spec:** docs/superpowers/specs/2026-12-10-combat-ui-design.md (Part 3: Animations)

## Global Constraints

- Clips start and end on Util/Pose's hold, so blending never pops.
- Uploads need the asset:read and asset:write scopes. They are not granted as of 2026-12-10: don't
  work around it, tell the owner.
- A weapon or move whose clip isn't uploaded keeps today's procedural behaviour. Nothing breaks
  for want of an id.
- No gore. Movement feel only from the references.
- `bash scripts/check.sh` must print "All checks passed". After adding files, run
  `rojo sourcemap default.project.json -o sourcemap.json`.

## Review Focus

1. **Double sounds.** A clip's marker and the old event-timed sound both play (two whooshes, two
   draws). Only clips listed in `Clips.VOICED` stand the event sound down.
2. **Remote characters.** Another player's replicated clip must voice its markers at their body,
   not at your camera, and an NPC with no clips must cost nothing.
3. **Holster interrupted.** Pressing another slot or dying mid-holster must not leave the gun
   stuck in hand, or block the next draw. Firing during the holster is refused by the server.
4. **Vault mid-reload or mid-swing.** The vault clip owns the legs and the left arm only; the
   right hand keeps the weapon's hold. A reload clip that is cut must not leave the arms posed.
5. **Old marker names.** The uploaded clips carry MagOut, MagIn, Slap, BoltBack, Tap,
   SlideBack, SlideRelease, Strike, Tell, Snap, Fire and Swap. Each one either has a sound or is
   deliberately left silent.

---

### Task 1: Sounds on the clip's timeline

**Files:**
- Modify: `src/shared/Config/Clips.luau`: add `MARKER_SOUNDS` and `VOICED`.
- Create: `src/shared/Util/ClipSounds.luau`
- Modify: `src/client/Controllers/SoundController/init.luau`
- Test: `src/server/Tests/ClipSounds.spec.luau`

**Interfaces:**
- Produces:
  - `Clips.MARKER_SOUNDS: {[string]: string}`: marker name → Audio.SOUNDS name;
  - `Clips.VOICED: {[string]: {[string]: boolean}}`: weaponId → which event sounds its clips voice
    (`Swing`, `Draw`, `Bolt`, `Holster`);
  - `ClipSounds.soundFor(marker: string): string?`;
  - `ClipSounds.voiced(weaponId: string, what: string): boolean`.

- [ ] **Step 1: Write the failing spec.** Its tests:
  - every `MARKER_SOUNDS` value is a key of `Audio.SOUNDS`;
  - `soundFor("Strike") == "Swing"`;
  - `soundFor("Grab") == "Draw"`;
  - `soundFor("BoltCycle") == "Bolt_Cycle"`;
  - `soundFor("Fire") == nil`, `soundFor("Swap") == nil` and `soundFor("Tell") == nil` (the shot and
    the mask sound on their own events);
  - `voiced("Knife", "Swing") == true`;
  - `voiced("K91Rifle", "Bolt") == false` (no clip yet);
  - `voiced("Nope", "Swing") == false`;
  - every `VOICED` entry names a weapon that has a clip id in `Clips.WEAPONS`.
- [ ] **Step 2: Run the specs.** Expected: ClipSounds fails to load.
- [ ] **Step 3: Implement.**
  - MARKER_SOUNDS:
    - Strike → Swing;
    - Grab → Draw;
    - Seat → Draw;
    - BoltOpen → Bolt_Open;
    - RoundsIn → Bolt_Insert;
    - BoltClose → Bolt_Close;
    - BoltCycle → Bolt_Cycle.
  - VOICED: Knife, ScrapMachete and PipeClub get `{Swing = true}`; their uploaded swings carry
    Strike.
  - SoundController voices each AG_Clip track an Animator plays, on the local character and on
    every tracked character. For each MARKER_SOUNDS name it connects
    `track:GetMarkerReachedSignal(name)`, and disconnects on `track.Stopped`. The sound plays
    with `play` for your own character, `playAt(root)` for anyone else's.
  - The melee whoosh on `Fired`, the Draw on `EquippedChanged` and the bolt-action
    `Bolt_Cycle` delay each stand down when `ClipSounds.voiced` says so.
- [ ] **Step 4: Run the specs and check.sh.** Expected: all pass.
- [ ] **Step 5: Play check.** Swing the knife at a dummy and log the Swing sound's start against
  the Strike marker: they match, and no whoosh plays on the click.
- [ ] **Step 6: Commit.** "Sound: a blade's whoosh lands with the cut"

### Task 2: Gun draws and holsters (R4, P9)

**Files:**
- Modify: `assets/blender/scripts/build_weapon_clips.py`: add `ak_draw`, `ak_holster`,
  `p9_draw` and `p9_holster`. Their markers: Grab on the draw, Seat on the holster.
- Create: `src/shared/Util/Holster.luau`
- Modify:
  - `src/shared/Config/Clips.luau`: `HOLSTER_TIME = {R4Carbine = 0.5, P9Sidearm = 0.4, K91Rifle = 0.55}`;
  - `src/server/Services/CombatService/init.luau`;
  - `src/client/Controllers/ClipController.luau`.
- Test: `src/server/Tests/Holster.spec.luau`

**Interfaces:**
- Consumes: Task 1's `Clips.VOICED`.
- Produces:
  - `Holster.delay(weaponId: string?, toEmptyHands: boolean): number`. It returns 0 unless a
    gun is in hand, the hands will be empty, and the gun has a Holster clip id.
  - The character attribute `Holstering`: seconds, set while it lasts.

- [ ] **Step 1: Write the failing spec.**
  - `Holster.delay(nil, true) == 0`.
  - `Holster.delay("R4Carbine", false) == 0`: a swap is quick.
  - `Holster.delay("Knife", true) == 0`.
  - Pretend a clip id is set (`Holster.delay` takes an optional `clips` table for the test):
    - `Holster.delay("R4Carbine", true, {R4Carbine = {Holster = "x"}}) == 0.5`;
    - for `P9Sidearm` it is `0.4`.
- [ ] **Step 2: Run the specs.** Expected: Holster fails to load.
- [ ] **Step 3: Implement `Holster.delay`.**
- [ ] **Step 4: Server.**
  - When `equip` would put the hands empty and the delay is above 0:
    - set `state.holstering` (a token) and the `Holstering` attribute;
    - `task.delay` the real holster, which runs only if the token still matches.
  - Any other equip, and death, holster at once.
  - Fire, reload and swing requests are refused while `state.holstering` is set.
- [ ] **Step 5: Client.**
  - ClipController plays `Holster` fitted to `Holstering` when it is set.
  - ClipController plays `Draw` for a gun as it does for a blade, fitted to
    `Actions.DrawBack`/`DrawHip`.
- [ ] **Step 6: Blender.** Build the four clips, reading the slung frames from CombatService
  SLUNG:
  - the rifle on UpperTorso: `CFrame.new(0.3,-0.4,0.68) * Angles(0,0,38°) * Angles(90°,0,0)`;
  - the pistol on RightUpperLeg: `CFrame.new(0.62,-0.05,0.05) * Angles(-90°,0,0)`.

  Then run `preview` and read the contact sheets. Expected: each draw starts with the gun where
  it rides and ends on the hold; each holster is the reverse.
- [ ] **Step 7: Export** the json and run check.sh and the specs. Expected: all pass.
- [ ] **Step 8: Commit.** "Guns: drawn from where they ride and put back"

### Task 3: The K-91 set

**Files:**
- Modify: `assets/blender/scripts/build_weapon_clips.py`:
  - add PARTS["K91Rifle"]["Bolt"], whose C0 is read from the in-game K-91's Bolt part;
  - add `k91_draw`, `k91_holster`, `k91_reload` (markers BoltOpen, RoundsIn ×2, BoltClose; 3.6 s),
    `k91_clear`, and `k91_fire(aiming)` (BoltCycle at 0.35 s; 1.3 s).

- [ ] **Step 1: Check the bolt.** In Studio, list the K-91 tool's parts. Expected: a part named
  Bolt that motorGrip joins. If there isn't one, rule the bolt animation out (the arm still works
  the bolt) and ledger it.
- [ ] **Step 2: Build and preview** the six clips. Expected: the hand reaches the bolt knob, and
  the clip goes into the receiver.
- [ ] **Step 3: Export.**
- [ ] **Step 4: Commit.** "K-91: drawn, fired, worked and reloaded by hand"

### Task 4: Vault and mantle

**Files:**
- Create: `assets/blender/scripts/vault_clips.py`. It builds `Body_Vault` (0.42 s) and
  `Body_Mantle` (0.6 s) as body_lib BodyClips. They own the waist, the left arm, the stance and
  the gait; the right arm is left to the hold.
- Modify:
  - `src/shared/Config/Clips.luau`: OWNS entries `Vault` and `Mantle`;
  - `src/client/Controllers/MovementController.luau`: an `ActionStarted` signal
    `(name: string, seconds: number)`;
  - `src/client/Controllers/ClipController.luau`: it plays them.
- Test: extend `src/server/Tests/ClipSounds.spec.luau` with a check that `Clips.OWNS.Vault`
  leaves `rightArm` out.

- [ ] **Step 1: Write the failing test.** Expected: it fails, OWNS.Vault is nil.
- [ ] **Step 2: Implement** the config, the signal and the playback. Run the specs. Expected:
  pass.
- [ ] **Step 3: Build and preview** the clips:
  - vault: the left hand planted on the top at about 35% of the move, the legs swung through to
    the right;
  - mantle: both hands on the top, a knee up, standing up.
- [ ] **Step 4: Export, then commit.** "Vault and mantle, authored"

### Task 5: Melee against the reference

- [ ] **Step 1: Render the contact sheets** with `preview` for Swing1–4, Critical, Block, Parry
  and Recoil of all three blades.
- [ ] **Step 2: Judge** them against memory combat-animation-reference:
  - fast M1s;
  - a hard torso twist;
  - the step-in;
  - the free arm flung out;
  - the coiled crit and its lunge;
  - the diagonal block;
  - the parry recoil.

  Ledger each as passing or to retune. Retune only the failing ones, in combat_clips.py or
  guard_clips.py.
- [ ] **Step 3: Commit** any retune. "Melee: <what changed>"

### Task 6: Upload, wire and judge in Play

- [ ] **Step 1: Build the KeyframeSequences.** In Studio, run `build_clips.luau` for every new or
  changed clip. Expected: a `.rbxm` in assets/animations for each.
- [ ] **Step 2: Upload.** Use `open_cloud_invoke` POST `/assets/v1/assets` (assetType
  Animation). If the scope is still refused, stop here: report it, and leave the ids empty.
- [ ] **Step 3: Wire the ids.** Put them in `Clips.WEAPONS` and `Clips.BODY`, and add the new
  sets to `VOICED`.
- [ ] **Step 4: Judge each in Play,** in game lighting:
  - the draws and holsters;
  - the K-91's shot and bolt;
  - the reload;
  - the vault and mantle.

  Capture a frame of each.
- [ ] **Step 5: Commit.** "Animations: uploaded and wired"
