# Gun and Hit Feel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Part 2 of the combat milestone: a tighter lower-left camera, a headshot neck snap on top of
the existing flinch, a black scope ring for the K-91, and a reverb and echo tail on every shot that
depends on the space you're in.

**Architecture:** The pure maths goes in `shared/Util` (Scope, ShotTail, and a pure kick function in
Pose) and is specced. The client keeps it thin:
- a Scope widget in HudController;
- a tail chain on the Audio API (AudioPlayer pool → AudioEqualizer → AudioReverb → AudioEcho →
  AudioDeviceOutput), in a new `SoundController/Tail.luau`;
- one extra attribute from CombatService.

**Tech Stack:** Luau strict, Rojo, Roblox Audio API, Spec.T specs run in Studio.

**Spec:** docs/superpowers/specs/2026-12-10-combat-ui-design.md, the "Part 2: Gun and hit feel"
section.

## Global Constraints

- Gate: `bash scripts/check.sh` prints "All checks passed"; specs green in Studio via
  `scripts/studio/run_specs.luau` with `Map.AREA = "Hub"`.
- Run `rojo sourcemap default.project.json -o sourcemap.json` after adding files.
- Visual feel only. Don't move bodies or hitboxes, and don't add shake on every hit.
- No scope image copied from a game, and no new uploads; the scope is built from frames.
- The tail adds length, not volume: shots must be no louder than they are now.
- Don't commit `src/shared/Config/Game.luau` (VERSION 0.20.0 waits for roads Task 16).
- Joints are found by name and may be Motor6D or AnimationConstraint; write only `Transform`
  (best practice: Avatar Joint Upgrade).

## What already exists (don't rebuild)

- **Target flinch.** CombatService.damage sets HitDir, HitPower and HitSeq on the victim. Every
  client's PoseController calls `poser:hit(direction, power)`, which kicks a body spring
  (FLINCH_DEGREES 34).
- **Your own flinch.** DamageFeedback shakes the camera and kicks the aim on Net.DamageTaken.

## Review Focus

1. **Scope.** Swapping from the K-91 to another gun mid-aim, or holstering while scoped, must
   clear the black ring at once. It must never get stuck over the screen.
2. **Tail with the mask on.** The tail must be muffled the same as the crack, or the gas mask
   leaks clean highs.
3. **Rapid fire.** The R4's full-auto must not run out of tail players, and must not start any
   that never stop.
4. **Headshot on a rig with no Neck joint** (a creature): no error.
5. **Camera in tight spaces.** The closer camera in the Undercroft's corridors must still be
   pulled in by the existing spherecast and never clip into walls.

---

### Task 1: Tighter, lower camera

**Files:**
- Modify: `src/shared/Config/Camera.luau` (SHOULDER_OFFSET)
- Test: `src/server/Tests/CameraFraming.spec.luau` (new)

**Interfaces:** Produces nothing new. CameraController reads SHOULDER_OFFSET as now.

- [ ] **Step 1: Write the failing spec "the shoulder camera sits close and low, as in the clips"**
  - `SHOULDER_OFFSET.Z` is between 4 and 5;
  - `SHOULDER_OFFSET.Y` is below 1;
  - `SHOULDER_OFFSET.X` is between 1.9 and 2.4.
- [ ] **Step 2: Sync and run specs.** Expected: FAIL, Z is 6.6.
- [ ] **Step 3: Set SHOULDER_OFFSET to `Vector3.new(2.1, 0.85, 4.4)`** and update its comment.
- [ ] **Step 4: Run specs.** Expected: PASS. Then `bash scripts/check.sh`, expecting "All checks
  passed".
- [ ] **Step 5: Judge it in Play** against SP/clip_sheet.jpg, with the rifle out in the Undercroft.
  - The character fills the lower left.
  - Walk into a corridor wall: the camera pulls in and doesn't clip (Review Focus 5).
  - Retune within ±0.3 if needed, keeping the spec's bounds.
- [ ] **Step 6: Commit** "Camera: closer and lower over the shoulder".

### Task 2: Headshot neck snap

**Files:**
- Modify: `src/shared/Util/Pose.luau` (pure `Pose.flinchKick`, a neck spring, and `hit` gains `head`)
- Modify: `src/server/Services/CombatService/init.luau` (set `HitHead` beside HitDir and HitPower)
- Modify: `src/client/Controllers/PoseController.luau` (pass `HitHead`)
- Test: `src/server/Tests/PoseFlinch.spec.luau` (new)

**Interfaces:**
- Produces `Pose.flinchKick(into: Vector3, power: number, head: boolean): (Vector3, number)`.
  - `into` is the shot direction in the root's space.
  - It returns the body spring velocity (the existing formula, unchanged) and a neck kick velocity
    in degrees per second (0 when `head` is false).
- Produces `Pose.NECK_SPRING = { frequency = 13, damping = 0.5 }`.
- `Poser.hit` becomes `(self, direction: Vector3, power: number, head: boolean?) -> ()`.

- [ ] **Step 1: Write the failing specs.**
  - "a body shot kicks the body as before and leaves the neck alone":
    `flinchKick(Vector3.new(0,0,1), 0.5, false)` returns `Vector3.new(0.85*34*22, 0, 0)` (within
    1e-6) and `0`.
  - "a headshot snaps the neck about 14 degrees and lets it settle": with the neck kick from
    `flinchKick(Vector3.new(0,0,1), 0.5, true)`, step `Spring.new(0, 13, 0.5)` at 1/60 s for 1 s.
    The peak is between 10 and 18; by 0.6 s, |position| < 1.
- [ ] **Step 2: Run specs.** Expected: FAIL, flinchKick is nil.
- [ ] **Step 3: Implement.**
  - `flinchKick` returns the body velocity from today's `hit` formula, and NECK_KICK (tuned so the
    peak lands near 14°) when `head` is true.
  - `poser.hit` uses flinchKick.
  - A scalar neck spring adds pitch back, `CFrame.Angles(rad(-neck), 0, 0)`, to the Neck joint in
    `apply`. Skip it when the rig has no Neck (Review Focus 4).
  - CombatService sets `victim:SetAttribute("HitHead", headshot)` before HitSeq.
  - PoseController passes `instance:GetAttribute("HitHead") == true`.
- [ ] **Step 4: Run specs and check.sh.** Expected: PASS, and "All checks passed".
- [ ] **Step 5: In Play,** headshot a raider or dummy in the hub range. The head snaps back and
  settles, with no errors in the console.
- [ ] **Step 6: Commit** "Combat: a headshot snaps the head back".

### Task 3: Scope ring for scoped sights

**Files:**
- Create: `src/shared/Util/Scope.luau`
- Create: `src/client/Controllers/HudController/Scope.luau`
- Modify: `src/client/Controllers/HudController/init.luau` (mount; hide the reticle by the scope's alpha)
- Modify: `src/client/Controllers/ViewmodelController.luau` (no gun model while a Scope sight is up)
- Modify: `src/shared/Config/Weapons.luau` (fix the comment that promises breath sway)
- Test: `src/server/Tests/Scope.spec.luau` (new)

**Interfaces:**
- `Scope.alpha(aimAlpha: number, threshold: number): number`: 0 at or below the threshold, 1 at
  full aim, linear between.
- `Scope.ring(viewport: Vector2): (number, number)`: the circle's diameter, 0.92 × the short side,
  and the stroke thickness that blacks out the rest of the screen,
  `math.ceil(viewport.Magnitude / 2 - diameter / 2) + 2`.
- The widget's mount returns `(dt: number) -> number`, a per-frame step that returns the alpha
  shown.

- [ ] **Step 1: Write the failing specs.**
  - "the scope fades in over the last stretch of the aim":
    - `alpha(0.85, 0.85) == 0`;
    - `alpha(1, 0.85) == 1`;
    - `alpha(0.925, 0.85)` ≈ 0.5;
    - `alpha(0.3, 0.85) == 0`.
  - "the ring's stroke covers the screen's corners": for 1920×1080, 1280×720 and 800×1280,
    `diameter/2 + stroke >= viewport.Magnitude/2`, and `diameter == 0.92 * min side`.
- [ ] **Step 2: Run specs.** Expected: FAIL, the module is missing.
- [ ] **Step 3: Implement.**
  - `Util/Scope`.
  - The widget: its own ScreenGui `AG_Scope`, IgnoreGuiInset.
    - A transparent circle with a UICorner (1,0) and a black UIStroke of the ring thickness.
    - Thin 2 px black crosshair lines across the circle, and a 6 px post rising from the bottom to
      the centre.
    - All of it with transparency 1 - alpha.
    - It shows only while `WeaponController.getEquipped()` has `ads.sight == "Scope"`. Otherwise
      the alpha is 0 at once (Review Focus 1).
    - It re-sizes on the viewport's size change.
  - HudController multiplies the reticle's alpha by `1 - scopeAlpha`.
  - ViewmodelController keeps the model unparented while the sight is "Scope".
  - The Weapons comment says what's true: a black-ringed 4x scope.
- [ ] **Step 4: Run specs and check.sh.** Expected: PASS, and "All checks passed".
- [ ] **Step 5: In Play,** grant and equip K91Rifle, aim (right mouse held) and capture.
  - The ring, crosshair and post show, with no gun model and no reticle.
  - Release: the ring clears.
  - Swap to the R4 mid-aim: it clears at once.
- [ ] **Step 6: Commit** "Combat HUD: a black ring for the scoped sight".

### Task 4: Shot tails by space

**Files:**
- Create: `src/shared/Util/ShotTail.luau`
- Move: `src/client/Controllers/SoundController.luau` → `src/client/Controllers/SoundController/init.luau`
- Create: `src/client/Controllers/SoundController/Tail.luau`
- Modify: `src/shared/Config/Audio.luau` (TAIL settings beside MASK_*)
- Test: `src/server/Tests/ShotTail.spec.luau` (new)

**Interfaces:**
- `type Space = "Enclosed" | "Street" | "Open"`.
- `ShotTail.space(area: string, style: string?, roofed: boolean): Space`.
  - It is "Enclosed" when `area == "Hub"` or `roofed`.
  - It is "Street" for the styles Downtown, Financial, Hospital, Contested, Industrial, Port and
    RailYard.
  - Otherwise it is "Open" (Forest, Reservoir, Suburbs, or no district).
- `ShotTail.gain(distance: number, rollOff: number): number` =
  `Audio.TAIL.volume * math.sqrt(1 - math.clamp(distance / rollOff, 0, 1))`.
- `Audio.TAIL = { volume: number, pool: number, spaces: { [Space]: { decay: number, wet: number, echoDelay: number, echoFeedback: number, echoWet: number } } }`.
  The wet levels are in dB.
- Tail (client):
  - `Tail.init(muffle: { high: number, mid: number, low: number })`;
  - `Tail.play(id: string, gain: number, speed: number)`;
  - `Tail.setSpace(space: ShotTail.Space)`;
  - `Tail.setMuffled(on: boolean)`.

- [ ] **Step 1: Write the failing specs.**
  - "the Undercroft and roofed places are enclosed; city districts are streets; the rest is open":
    - `space("Hub", nil, false)` is "Enclosed";
    - `space("SouthEast", "Downtown", true)` is "Enclosed";
    - `space("SouthEast", "Port", false)` is "Street";
    - `space("North", "Forest", false)` is "Open";
    - `space("Suburbs", nil, false)` is "Open".
  - "a far shot keeps its tail longer than its crack":
    - `gain(0, 900) == Audio.TAIL.volume`;
    - `gain(900, 900) == 0`;
    - `gain(1200, 900) == 0`;
    - `gain(450, 900)` ≈ 0.7071 × volume, which is more than 0.5 × volume.
  - "an enclosed space rings longest and the open is short and soft":
    - the decays run Enclosed > Street > Open;
    - Street's echoWet is more than Open's echoWet;
    - the pool is at least 6.
- [ ] **Step 2: Run specs.** Expected: FAIL, the module is missing.
- [ ] **Step 3: Implement.**
  - **Pure parts:** ShotTail, and Audio.TAIL with the volume no higher than any shot's own volume.
  - **Move the file:** `git mv` SoundController into a folder (the require paths stay the same),
    then regenerate the sourcemap.
  - **The Tail chain:** build it once under SoundService.
    - The pool: Audio.TAIL.pool AudioPlayers (round robin, a player restarts when reused, so none
      leak; Review Focus 3).
    - Each player is wired to one AudioEqualizer (bypassed unless muffled), then an AudioReverb
      (DryLevel -80, wet and decay set by the space), then an AudioEcho (DryLevel 0, the space's
      echo), then an AudioDeviceOutput.
    - Set each AudioPlayer's `Asset`, not AssetId.
  - **SoundController:**
    - shotSounds plays the tail with the same recording as the crack, its pitch, and
      `ShotTail.gain(distance from the camera, def.rollOff)`; 0 distance for your own shot.
    - Every 0.25 s it sets the space from the camera: Map.AREA; Map.districtAt for the style;
      `roofed`, a 40-stud upward raycast that excludes characters.
    - stepMask calls `Tail.setMuffled(inUse)` (Review Focus 2).
- [ ] **Step 4: Run specs and check.sh.** Expected: PASS, and "All checks passed".
- [ ] **Step 5: In Play in the hub,** measure the tail with a QA AudioAnalyzer wired off the
  AudioEcho.
  - Fire the R4 once with the space forced to Enclosed, then to Open. Read the RmsLevel every
    frame and note the time until it falls below -60 dB. Enclosed must be the longer.
  - Hold full-auto for 3 s: no errors, and the pool count unchanged.
  - Mask on: the equalizer is not bypassed.
- [ ] **Step 6: Commit** "Sound: shots ring on in the space they're fired in".

### Task 5: Look pass and ledger

- [ ] Capture in game lighting:
  - the rifle out in the Undercroft (the camera);
  - a headshot frame;
  - the K-91 scoped.
  Check each against the clips for feel, not for copying.
- [ ] Ledger anything retuned as a `Ruling:`.
