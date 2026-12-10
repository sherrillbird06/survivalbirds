# Combat, UI and feel — design

Owner's direction, 2026-12-10: four gameplay clips and one reel, sent "to understand how I want combat
and the ui to look like … also the overall feel and animations of the game". Notes on what they show
are in the memory file combat-ui-references. The owner made two calls:

- **A compact combat HUD.** Reticle, hit marker, weapon/ammo/health cluster and E prompts, shown only
  while a weapon is out and faded away otherwise. Exploring stays HUD-free.
- **When:** first planned for right after 0.20.0. On 2026-12-10 the owner then said to stop the roads
  at a good point and start this. Roads paused after Task 11, and resume at Task 12 afterwards.

## Intent

The game should feel like the clips when you fight. That means a tight shoulder camera, a small clean
reticle, hits you can feel, and a readout that is there when a gun is up and gone when it isn't. The
quiet, HUD-free walk stays as it is. Feel, layout and mechanics come from the clips. Their art,
icons and exact UI do not: two of the clips are a real game (Factions Rearmed).

**Anti-goals:** a cluttered always-on HUD, hotbars or bars while exploring, damage numbers, copied
icons, and Roblox's default prompt bubble.

## What exists today

- An over-the-shoulder camera with lean, ADS, recoil and shake (CameraController).
- Movement states: walk, sprint, crouch, prone, slide, roll, vault/mantle.
- Shot effects: muzzle flash, tracer streaks, impacts, blood (VfxController).
- Server-checked hits (CombatService with HitValidation and Rewind), reaching the client as
  Net.HitConfirm.
- HUD widgets from before the no-HUD call, still in HudController but unmounted: Crosshair (a
  spread circle), HitFeedback, AmmoPanel, Vitals (flat bars), Hotbar, Posture. Mounted today:
  DamageFeedback, Notices and Radiation.

## The milestone, in order (my call; each part gets its own plan)

1. **Combat HUD** (this plan, below).
2. **Gun and hit feel.**
   - The camera framed tighter and lower-left, as in the clips.
   - Layered sound per shot and per hit (crack, tail, flesh or metal impact) on the Audio API.
   - A short hit flinch.
   - A black scope ring for scoped sights.
3. **Animations**, made in Blender (the reel's lesson):
   - gun handling: draw, reload, holster;
   - melee, judged against combat-animation-reference;
   - vault.
   Each animation's sound sits on its own timeline.
4. **Menus:** the pack and crafting restyled as dark see-through panels with thin rules, condensed
   white type, and crafting cards with recipe slots.

## Part 1: Combat HUD

### When it shows

- "Armed" means WeaponController has a weapon equipped (gun or melee).
- Drawing a weapon fades the HUD in over 0.2 s.
- Holstering (V) fades it out over 0.6 s.
- While armed, the cluster dims to 40% after 6 s with no shot, reload or swing. Any of those, or
  taking damage, brings it back to full.
- Reticle and hit marker follow the same fade. The reticle also hides while aiming down iron
  sights, as it does today.

### What it shows

- **Reticle:** the existing spread circle, thinner (1 px) and smaller. A melee weapon shows a dot.
- **Hit marker:** four short arc segments around the reticle in place of the X. White on a hit, red
  on a kill, larger on a headshot. Still no damage numbers.
- **Bottom-right cluster**, about 260 × 110 px:
  - the held weapon as a flat white silhouette, drawn live from its own model in a ViewportFrame
    (no icon art, so every weapon has one);
  - the magazine count large and the reserve small ("24 / 90"); a reload fills a thin rule under it;
    melee weapons show no ammo;
  - a segmented arc on the left: health on an outer arc of 24 ticks, stamina on a thinner inner arc;
  - small helmet and vest glyphs when that gear is worn, dim as its armor wears down.
- **Prompts:** a custom ProximityPrompt look in place of Roblox's bubble: a small key box ("E", or the
  gamepad glyph via PreferredInput) and a word, in condensed white type on a dark see-through
  backing. **My call:** prompts show whenever something is in reach, armed or not, because hiding
  them would stop you looting or opening doors unarmed. Only the combat readout is armed-only.

### How

- A Roblox **StyleSheet** holds the HUD's look: condensed white type, see-through dark backing,
  1 px rules. It is linked to the HUD's ScreenGui, as Roblox now recommends over per-object styling.
- The pure parts go in `shared/Util/CombatHud.luau` and are specced:
  - fade alpha from (armed, time since draw or holster, time since activity);
  - lit ticks from a 0–1 value;
  - ammo text.
- Widgets keep HudController's `mount(gui) -> update` shape. Crosshair, HitFeedback and AmmoPanel
  are reworked in place. Vitals and Hotbar stay unmounted. The new cluster is `CombatCluster`, and
  the prompts are `Prompts`.
- Gear glyphs are two small white PNGs drawn by a Python script and uploaded to the owner's
  inventory, the same route the road textures took.

### Done when

- Specs are green and `scripts/check.sh` passes.
- In Play, a capture with a gun drawn shows the reticle and cluster. Holstered, there is no HUD. Idle
  for 6 s, the cluster dims. A hit shows the arcs. A crate's prompt shows the new style.
- Judged in game lighting, against the clips for feel and not for copying.

## Left to the builder

Exact pixel sizes, tick spacing and fade curves within the numbers above. The silhouette's camera
framing per weapon. The prompt's hold-progress look.

## Part 2: Gun and hit feel

Written 2026-12-10, after Part 1 shipped to the branch. The owner's standing instruction for this
run is to go ahead and approve anything that would wait on them, so this section was approved on
their behalf; it is meant to be read and corrected.

### What is there already

- Taking damage already flinches you: DamageFeedback shakes the camera and kicks the aim on
  Net.DamageTaken, and draws the red edge. That part of "a short hit flinch" is done.
- Shots play one recording each (Audio.SOUNDS `*_Fire`), through Sound instances.
- The K-91 Longrifle has `sight = "Scope"` and a 0.2 FOV scale, but no scope view: comments name
  a HudController/Scope that was never written, so aiming it shows the gun's own model up close.
- The camera sits 6.6 studs behind and 2.5 to the side; in the clips it is closer, and the
  character fills the lower left.

### What changes

1. **Camera.** SHOULDER_OFFSET moves closer and lower, about (2.1, 0.85, 4.4), so the character
   is bigger in frame and sits lower left. The exact numbers are judged in Play against the clip
   frames.
2. **The target flinches.** When your hit lands, the model you hit jerks for a moment:
   - its waist turns away from the shot, about 8° out in 0.06 s and back over 0.2 s;
   - a headshot snaps the neck instead, about 14°;
   - on a kill the pose holds 0.05 s before the fall, the game's hit-stop.
   It is visual only, on your own client: it writes the Motor6D Transform after animation and
   never moves the body or its hitbox. HitConfirm gains `target`, the model hit, so the client
   knows what to move.
3. **Scope view.** Aimed in past the first-person threshold with a Scope sight, the screen goes
   black outside a circle, with thin black crosshairs and a thicker post below. The gun's model is
   hidden while the scope shows, and the view fades in with the aim.
4. **Shot tails on the Audio API.** Every shot keeps its crack and gains a tail: the same recording
   run through an AudioReverb, plus an AudioEcho in the open, set by the space you're in.
   - **Undercroft and indoors:** long, dense reverb.
   - **Streets:** echo off the buildings.
   - **Forest:** short and soft.
   A far shot is mostly tail and a near one mostly crack.

### Approaches

- **Flinch:** a procedural twist of the motors (chosen: no assets, any rig, ships now). Blender
  hit-react clips are better, but they belong to Part 3 and can replace this later. Particles
  alone don't read as a reaction.
- **Scope:** a circle whose UIStroke is wide enough to black out the rest of the screen (chosen:
  code only, crisp at any size). An uploaded scope PNG waits on moderation. A rendered lens costs
  a viewport.
- **Tails:** reverb and echo on the Audio API (chosen: no new recordings, and the space changes
  the sound). Store tail recordings for each space would mean an asset hunt and listening tests.
  SoundService.AmbientReverb is global and would wash every footstep.

### Anti-goals

Moving bodies or hitboxes for feel. Shake on every hit. A scope image copied from a game. Gun
sounds louder than they are now: the tail adds length, not volume.

### Done when

- Specs are green and `scripts/check.sh` passes.
- In Play, judged in game lighting against the clips:
  - the camera frames the character lower left;
  - a hit creature or dummy visibly jerks and settles back exactly;
  - the K-91 scope view shows its ring;
  - a shot in the Undercroft rings longer than one in the open.

### Left to the builder

The exact offsets, angles and timings within the numbers above, the scope's line weights, and the
reverb and echo settings for each space.

## Part 3: Animations

Approved on the owner's behalf, as their standing instruction says ("anything that requires my
input feel free to go ahead and auto approve it"). The calls below are mine.

### Why

The reel's lesson: animate in Blender, not the default animator, and lay each sound on the
animation's own timeline, so the whoosh lands with the cut and the click with the magazine. The
clips show a rifle slung on the back and drawn over the shoulder, and vaulting.

### What exists

- **Melee:** every move is authored in Blender in the reference's style (combat_clips.py,
  guard_clips.py), with the draws.
- **R4 and P9:** reload, clear and fire are authored. The draws are procedural reaches
  (Actions.DrawBack, DrawHip), and putting a gun away is instant.
- **K-91:** nothing authored; it keeps the procedural pose.
- **Vault and mantle:** move the body procedurally and have no animation
  (Movement.ANIMATIONS is empty).
- **Sounds:** the clips already carry markers (MagOut, MagIn, BoltBack, Strike…), but nothing
  listens to them. Reload sounds are timed by fractions of the reload (SoundController RELOADS),
  and the whoosh plays on the click, before the wind-up.

### What this part adds

1. **Sounds on the clip's timeline.** A marker named in a table (Config/Clips MARKER_SOUNDS)
   plays its sound when any character's clip reaches it: your own unpositioned, others' at their
   body.
   - A weapon whose clip carries the markers no longer plays the timed reload steps, or the
     whoosh on the click.
   - The whoosh moves to the Strike marker.
2. **Gun draw and holster, authored.**
   - The R4 and the K-91 come off the back, over the right shoulder.
   - The P9 comes up from the right thigh.
   - Putting a gun away to empty hands (V, or its slot pressed again) plays the reverse. The
     server keeps the gun in hand for the holster's length, and it can't fire or reload in that
     time.
   - Swapping straight to another weapon stays quick: no holster, only the next draw.
3. **The K-91 set:** draw and holster; the reload (bolt up and back, the stripper clip pushed in
   in two strokes, bolt home); fire and aimed fire with the bolt worked after each shot; the jam
   clear.
4. **Vault and mantle.**
   - Vault: a left hand planted on the top, legs swung through to the side.
   - Mantle: both hands on the top, a knee up, stand.
   - Each is fitted to the move's time. The right arm keeps whatever it holds.
5. **Melee, judged against the reference.** Contact sheets of every swing against
   combat-animation-reference. Only what falls short is retuned.

### Approaches

- **Clips from the existing Blender pipeline** (chosen). The anim_lib and build_weapon_clips
  solvers start and end each clip on Util/Pose's own hold, then build_clips.luau makes the
  KeyframeSequence and Open Cloud uploads it. Alternatives:
  - Roblox's Animation Editor by hand: the reel's lesson is against it.
  - Studio's generated animations: no control over the hold they must end on.
- **Holster delay on the server** (chosen), because that is where the weapon lives. Delaying the
  client's request instead would let a lagging client fire through it.
- **Markers, not time fractions**, so a clip retimed in Blender keeps its sounds in step with no
  code change.

### Constraints

- Uploads go to the owner's inventory through Open Cloud. This needs the asset:read and
  asset:write scopes, which aren't granted today (2026-12-10). Everything up to the upload is
  built and committed without them. Until a clip is uploaded, the game keeps today's procedural
  pose for it.
- Clips start and end on Util/Pose's hold, so blending in and out never pops.
- No gore. Nothing copied from the reference clips beyond movement feel.

### Done when

- Specs are green and `scripts/check.sh` passes.
- Blender contact sheets of every new clip read as intended.
- Once uploaded, judged in Play in game lighting:
  - each draw comes from where the weapon rides, and each holster goes back there;
  - the K-91's bolt moves on each shot;
  - a vault plants a hand;
  - the reload's clicks land with the magazine.

### Left to the builder

Each clip's exact keys and timing within the times above, the holster times (0.4–0.6 s), and
which markers each new clip carries.
