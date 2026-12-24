# Final touch-up: things found on the way and left for later

## P1, sculpt pipeline (2026-12-21)

**Operators that failed in background mode: none.** Every operator in sections 1.1-1.3 ran under
`blender -b` (5.2.2), so no fallback was needed.

Corrections to `sculpted-buildings.md` to carry into P2 and the building jobs:

- **Scan displacement rests near 0.82, not 0.5.** raw_plank_wall reads 0.816 and damaged_plaster 0.821.
  With `mid_level` 0.5 the whole surface moves. `scan_midlevel` measures it.
- **`max_ray_distance` = 2 x extrusion is too short for deep cuts.** It has to reach the deepest cut from
  the cage: extrusion + depth x 1.75, because rays run slantwise at corners (`measure_cage`).
- **Plain normal displacement makes fins at outside corners.** The corner piece moves each face inward and
  fades that out round the corner (`corner_relief`).
- **Noise finer than about 50 waves a stud is lost at 128 px/stud**, and costs T3, T4 and T5.
  `octave_cap` stops it there.
- **A step as deep as the plaster (0.07 studs) belongs in the game mesh.** In the maps alone the brick
  courses slid against the dense mesh and T5 stayed under 0.80.
- **T4's 6-level seam limit can't be read raw.** The two sides of a seam sit on a rounded edge, where the
  sculpt itself steps by about 70 levels of normal. `seam_steps` compares the map's step with the sculpt's.

Left over:

- The spec files are in `finish/` in the main checkout, not in `docs/` as the queue says.
- The game mesh's outline stays smoother than the sculpt's: the small nicks along the plank's edges and
  the crumbled lip of the plaster are in the maps only.
- T4's blue-channel line can't fail after `limit_tilt`; read the "before" number (0.9% plank, 0.5% corner).
- T4 averages over all seams, so one bad seam could hide.
- `limit_tilt` lays back normals that lean past 80 degrees (chip walls). Chips cut into the game mesh
  itself would not need it.
- **T2 on boards:** 16 radii barely change on a board 0.12 thick (about 0.02 studs between very different
  planks), so `check_unique` judges by edge offsets, which T2 allows. About 1 random pair in 8 still
  lands under 0.03, so any job that places several planks must run T2 on them and reseed the close pairs.

## O0, zone kit test piece (2026-12-22)

Measured in Studio, for every zone job:

- **A full top voxel stands 2.0 studs above the height you write.** Half occupancy (0.5) puts the surface
  exactly at it. `build_zone_plot.luau` shows how.
- **Slate and Basalt terrain is lumpy**: 0.4 studs either way on Slate, 0.8 on Basalt. Every other palette
  base is flat. On ballast this half-buries sleepers; never lay a floor or a rail straight on Basalt.
- **Terrain and parts don't draw a MaterialVariant whose maps are held in memory.** Only an import shows
  the real ground, so the plot previews it on draped tiles.
- **A mesh made with EditableMesh isn't centred on its part**; an imported one is.
- **Studio's grass blades are most of the triangles**: 441,000 of the plot's 559,000.
- **Slots**: the palette takes 23-46, so 17 are left. Ten zones with 3 extras each (30) fit only if zones
  are separate places.

Left over:

- **Before O1: ferns and flowers may sprout on wet mud and silt.** `FoliageController` picks plants by base
  material, and both grounds share Mud with the forest floor. Read the terrain slot, or clear those two.
- The kit's three halt sheets are 4096 x 4096 each. Check texture memory once they are imported.
- About half of each birch spray card is clear, so a wood of them costs overdraw.
- Old asphalt's long crack and the concrete joints repeat every 12 studs. Terrain's Organic pattern should
  break the asphalt up; check after the import.
- `rbxgameasset://Images/<name>` in `setup_zone_kit.luau` is untested until the images are imported. If it
  fails, fill in IDS.

## O0, rest of the zone kit (2026-12-22)

- **Frame time: 60 fps is close but not held in the halt view on the build laptop** (Radeon 840M, plugged in,
  nothing else running, Studio in Edit at quality 21, viewport 1641 x 726). Before and after the plants'
  distances were cut (Config/ZonePlants FAR, GONE, THIN, CLOSE), alternating: with the textures as the test
  place holds them, GPU 28.6 to 22.5 ms and mean frame 38.7 to 28.5; with far plants on 256 px maps, to stand
  in for mipmaps, GPU 18.1 to 16.3 ms and mean frame 22.0 to 20.0, with 45% to 9% of frames over 20 ms.
  Triangles 1,229k to 812k. The ticket office, path and wide views hold 16.7 ms on the 256 px maps.
- **Textures staged in memory have no mipmaps**, so far plants cost more in the test place than they should
  once imported. Time it again after the import, at 1080p, on a mid-range PC, before spreading the plants.
- **A bevel whose stored normal points away from its own face is lit by a sun behind the wall**: bright
  lines along joints. `part_lib.square_up` corrects it on every part. Look there first for such lines.
- Two parts with one name share one stored bake, and the second overwrites the first. `build_halt.part`
  now refuses a name that is taken.
- A shot at the ticket office's door or window marks the flat collider, up to half a stud in front.
- The door steps' handrail has no collider. The crossing's colliders are small steps (0.31 at most).
- White wall marks are for painted or dark walls; on pale brick use the black ones.
- Models in the plot don't set `LevelOfDetail`; set SLIM when a zone is built from the kit.
- The plot's ground preview leaves a few untextured cells on the ballast. The terrain itself is whole.

## Slice notes (merged from the Suburbs branch)

Things noticed and not fixed, to clear in the slice's final pass (after piece 3), or sooner if the
owner asks. Newest piece first. Each line says what is wrong and, where known, the fix.

## From finishing piece 2 (doors, garage leaves, body loot), 2026-12-18

Notes, links and frames: docs/references/slice/animation-video-notes.md ("Doors, garage leaves and
bodies"). Renders: docs/previews/piece2.

- None of the five new clips is on a prompt yet. HouseDoorPush/Pull wait for the front doors to be
  split out of the Town_Kit as hinged leaves; GaragePush/Pull wait for a garage in the street
  (Soviet steel double leaves); LootBody waits for NPCs that leave a body to search. Wiring each is
  `Clips.doorClip(kind, pushes)` or `Clips.INTERACT.body` in InteractController, as the gate's is.
- When a front door or garage leaf is wired, check its MARKS `to` against the leaf's real swing,
  as the gate's was (riding the gate to its Release left the hand 4 studs off). The house `to` is
  the Release (0.62 s), the garage's 0.99 s (push) and 1.2 s (pull).
- When wiring (code review, 2026-12-18): the hand IK draws only the right arm to one handle point.
  LootBody's right hand pats down and digs (six keys, 0.38-0.85 s) and would be pinned to that
  point from 0.25: start its window at about 0.38 with a handle() that follows the pocket, or skip
  the IK. The left hand on the collar and both palms on a garage leaf get no IK: add a left-arm
  IKControl or rely on the stand placement, and say which. House doors and garages also need
  Interact.STAND entries and a handSide like GATE's.
- InteractController's no-marker fallback fires at act * MAX_SPEEDUP + 0.2 s of wall time; a door or
  garage clip slowed to fit a longer hold could have it fire before its real marker (GaragePull:
  1.0 s fallback against a later Give). Check when wiring.
- No clip lifts a garage's drop bolt or bar hasp: the leaf is taken as unbolted. Add a bolt beat
  (bend, lift, then the heave) when the garage model has one.
- GaragePull's arms are straight and fall 0.44-0.64 studs short of the leaf's edge at the heave;
  fine with no leaf drawn, recheck against the real leaf.
- Kneeling clips (Pickup, OpenPack, SearchLow, LootBody) dip about 0.2 studs at the start of the
  stand-up before rising (_then_rise); it reads as the weight shifting onto the front foot.
- Fixed here: Pickup's and OpenPack's hips hovered over the kneel for the whole hold (0.5 and 1.45
  studs too high: the floor lift ran away on the front shin), then dropped as they stood. Their front
  foot now lands 0.55 ahead (was 0.75 and 0.8); the hips hold at the kneel. Body_Pickup.rbxm and
  Body_OpenPack.rbxm changed.
- OpenPack's hands still fall about 0.7 studs short of the pack (keyed 2.0 ahead and 0.44 over the
  floor); it was 1.2 short before the fix. Lean the trunk further (as Pickup's -40) or key the hands
  nearer the pack's real place (Interact.STAND.pack 1.4).
- SearchLow (a squat on both feet) also holds its hips about 1.45 over what its keys ask; it may be
  the same runaway or the squat's real limit. Not changed: check it before the slice's final pass.

## From piece 2 (animations), 2026-12-18

- Log house one-file FBX (26382eb) imports at the size of the whole map and empty inside: fix the export scale, and say whether the inside is meant to come from the job-1 house underneath.

### Waiting for piece 1 (the street itself)

- Garage doors and the garage-roof mantle aren't built: the slice's stand-in street has no garage.
  The mantle is modelled on the YardBin (top 5.21 studs), the tallest climbable thing there.
- The real Suburbs' gates aren't tagged AG_Gate: only the staged slice street's three gates open
  and shut (GateService).
- House front doors are baked into the Town_Kit meshes: they can't open, so they have no prompt or
  clip. They need splitting out of the kit as hinged leaves (the gates' MoverController/GateService
  path then works for them).
- Furniture doors and drawers are baked into the Town_Kit meshes too: a search has its body clip
  and hand IK but nothing on the furniture moves. SearchPull's hand drifts up to 0.37 off the door
  edge mid-swing because no door swings with it.
- YardMailbox reads American (off-setting): replace in piece 1.
- The Town_Kit split (doors, drawers, gate posts as separate MeshParts) is the fix for the three
  lines above.

### Interactions (press F)

- Gates: the hand rides the leaf for the first half of the swing, then lets go (MARKS to 0.36).
  After a long walk-up (2.5+ studs) the clip starts as the walk stops and the hand meets the
  handle 1.25 off, closing to 0.53; after a short one it holds 0.27-0.38. A walk that ends in a
  stop pose before the clip would fix it.
- Shutting a gate that hangs open into the yard, from the street, stands the body 0.7 inside the
  gateway (2.0 out from the leaf's free end) and the leaf swings past it. A real reach-in-and-pull
  (step in, take it, walk it back) would read better.
- The gate post turns with the leaf (the leaf and post are one mesh in build_town.py's fences()).
- The pack's hand comes within 0.27-0.35 of the zip line, not onto it: kneeling upright, the right
  arm can't reach further across the 1.64-tall bag. A pack with its own zip pull (a separate part)
  would let the clip be keyed exactly to it.
- OpenPack has two sub-frame IK spikes of about 0.11 studs (at 15% and 69% of the clip) where the
  kneeling leg's knee flips; invisible at 60 fps, but the leg solve should be smoothed.
- Letting go of F mid-kneel (SearchLow, OpenPack) stops the clip with the normal fade and drags the
  stepped foot home along the floor. The rise should play out on a let-go too.
- Short walks (under one stride: the walk-up to a search, a 0.25 s tap) slide the feet 0.3-1.0
  studs at start and stop: the walk clip's 11-frame fade-in. A start/stop step clip would fix it.
- The weather siren's watch glance (WeatherController -> WatchController.glance) cancels a hold that
  starts in the first seconds after deploying.
- MOVE_TO_SHORT (0.9) is a measured engine tolerance (Humanoid:MoveTo stops 0.80-0.93 short at
  WalkSpeed 12); re-measure if WalkSpeed changes.
- No NPC body loot: enemies drop no body to search, so there is no body-loot clip yet.
- The interaction hand (IKControl) is made on the owning client, so other players see the clip
  without the hand landing on the handle.
- A gate never shuts on a body, but only models with a Humanoid count: future creatures without
  one won't block a shut (GateService.blocked).
- Gate prompts don't need line of sight (as every prompt), so a gate can be worked through a
  fence within reach.
- Walking up during a search hold may make another nearby prompt the closest one (a row of
  drawers), which ends the hold; not tested.
- Searches weren't re-run in a playtest after the code-review fixes (the test spots were already
  cleared); gates and pickups, on the same code path, were.

### Moves and clips

- Footsteps are played by distance walked, not from FootStep markers in the clips.
- The vault's hand plant lands exactly only from a 2.0-stud press distance; nearer or further it
  floats or sinks a little.
- MANTLE_AHEAD (1.0) is a start value.
- The stock jump is about 7 studs high; the vault and mantle are keyed around it.
- The Tall body type scales the rig 5%: clips keyed on the blocky R15 drift by that much on it.
- The walk loop's hands reach a little mid-air at the top of the swing.
- The P9 draw waits about 11 frames for the server before the clip starts; the knife draw clip
  starts 12 frames after the key.
- Animation priorities are set in code at load (Clips.PRIORITY_OF), not at publish: set them on
  upload, then the code line can go.
- Blades have no Holster clip.
- The Run swing's reach is clamped so the hands don't cross the body; the clamp shows at full
  sprint.
- Temporary local ids (KeyframeSequenceProvider) break Clips.nameOf in a playtest; real ids fix it.
- ScrapMachete and PipeClub stances need recapturing and re-exporting (as the Knife was).
- body_lib.check() still reports an elbow error of 0.19 (PipeClub) and 0.18: pre-existing.
- Older clips were exported on the NPC rig's rest pose; the piece-2 clips plant the feet on the
  game's standing stance (vault_clips.STAND). Re-export the older ones on the stance.

### Enemies

- NPCs have no hit-reaction clip: a blow on an enemy only shows the pose flinch.
- NPC stock animations thrash (the default Animate restarts walk/idle) under the attack clips.
- NPC clips still plant the feet on the rig's rest, not the standing stance.
- Some hits land at 0.18 power for no clear reason (seen in the Zealot fight): check the damage
  share.
- A spawned Zealot fell out of the world (y -501) after its first blow in the TestGround test.

### Process

- A Studio playtest with Map.AREA "SouthEast" (the repo value) never spawned the player: the
  server script timed out in Shared.Loader building the area. Playtests in this piece ran with
  "Hub" set in the place only.
- The worktree was rebased from a stale main (a97b121) onto world/overgrowth (5804d14) before this
  piece; check the merge base before merging.
- Studio client captures taken while the window is unfocused come out stale (the last rendered
  frame).

## From the gait redo (fluid jog, sprint and crouch), 2026-12-18

- Jog (Body_Walk): peak jerk / RMS 4.12 against the sheet's 4.0 (D4). The spike is at the foot's
  landing and moves with where the landing falls between frames (4.1-4.8 over sub-frame shifts);
  every other line of the D table passes.
- Crouch (Body_CrouchWalk): knee at contact was 49 degrees against the sheet's 60-90. Fixed in the
  video pass below (deeper crouch, 62.8).
- Land ahead 0.39-0.44 L against the sheet's 0.15-0.3: what keeping the cadence with planted feet
  costs (the owner's call, 2026-12-18). Reported as info in the D tables.
- Sheet A5 (play a loop within 20% of its speed, else switch clips) is not met: gaitSpeed still
  plays 0.08-1.6x. Below about 9.6 studs/s the jog plays slow, which needs a true walk clip (and
  a slow crouch) to switch to.
- Vault into the jog: the jog's left foot lands 0.61 studs ahead, the vault's 0.5, so the planted
  foot shifts 0.11 studs over the 0.1 s hand-over (GAIT_ENTRY Vault 0.518).
- Feet slide was checked on the clips (planted toe drift 0.000 studs in every loop) and the
  playback speed is unchanged (gaitSpeed scales by speed only), but not measured in a playtest.
- Sideways, backing up and the crouch's slow creep are still the pose layer's procedural gait.
- Studio's execute_luau no longer reaches localhost ("private/reserved IP addresses"), so
  scripts/studio/sync.luau and build_clips.luau can't fetch or post. The .rbxm clips are now built
  offline with tools/clips_to_rbxm.py (checked identical to the Studio-built Body_Roll), and specs
  ran in a place built with rojo and opened in Studio.
- E4: there was no docs/references/animation/ folder, so the renders weren't set beside
  reference-game frames. The video pass below saved frames in docs/references/slice/animation-frames/;
  the before/after renders still sit beside the old loop, not beside those frames.
- The new GAIT_ENTRY phases and the kept loop Neck assume the re-baked loops are uploaded: until
  bob uploads the six new .rbxm and their ids go into Clips.BODY, the old Run and CrouchWalk
  uploads play with the new entry phases (a roll or slide may pick up on the wrong foot) and their
  own keyed Neck now shows. The Walk ids are still empty, so the jog runs on the pose layer.
- The Neck yield also lets a roll, slide, vault or mantle key its own head on the move (they own
  the gait); they key the Neck, but nobody has looked at it in game yet.

## From the gait pass toward the video references, 2026-12-18

Notes, links and frames: docs/references/slice/animation-video-notes.md.

- Pelvis roll and side sway were left at the Fluid sheet's values. Phantom Forces (rear view, blocky
  R15) shows more; that is the next lever if the hips still read stiff.
- Jog hip jerk 4.14 against the sheet's 4.00 (4.12 before), as above.
- At the end of the backswing the sprint's forearm corner brushes the chest by up to 0.10 studs (the
  old sprint had 0.05); the jog's hand passes the hip at 0.06.
- The crouch slide's hand-over: the new crouch's planted foot sits 0.045 studs off the slide's at
  GAIT_ENTRY 0.417 (the phase itself is unchanged).
- Lean, sprint knee lift, crouch depth and crouch arms now sit outside the Fluid sheet's D7/B ranges
  on purpose (the video wins); gait_checks.py VIDEO lists each one with its source. bob made the
  video ranges the standard (2026-12-18), so these are settled, not leftovers.

## From O1, the Suburbs test piece, 2026-12-23

- The Suburbs' load distance is 448 studs, with no added haze. The water tower stands further than that from
  the halt and the west lanes, so it needs one always-loaded far copy to be the zone's flag from there.
- At 448 studs the edge shows as a dark band low on the horizon across open fields. Tree belts and houses hide
  it elsewhere; judge the fields again once they are built and planted.
- Frame time on the test laptop (integrated graphics, below mid-range): lane 32-49 ms, house at 25 studs 53 ms,
  tower 17-40 ms, garages 9-15 ms, room 9-18 ms. 60 fps on a mid-range PC is not proven: measure after the import.
- A log house is about 271,000 triangles; the LOG TERRACE HOUSE sheet says 150,000. No mesh is over 19,000.
- The daylight that comes in through the house windows is set by the preview script only. The game needs the same
  lights on the client, following the clock.
- Where open ground ends, at the zone's edge or at the 448-stud load distance, a band of the air's own colour shows
  above it: brown-orange at golden hour, dark grey under overcast. Tree lines hide it from the lanes, not from the
  farm field, the pond or the crossing road.
- Studio can't hold the whole zone's sculpted ground in memory before the import, so it was looked at one place at a
  time. Look at it whole, and walk it, once the tiles are imported.
- The sculpted ground stops at the zone's edge (2,400 x 2,080 studs); what lies past it waits for the big map (W0).
- The culvert under the railway is a closed bank: the stream stops at it on both sides until the culvert is modelled.
- The meadows read thin past about 40 studs, where low grass stops being drawn. Look again once the frame rate is known.
- The plant kit has no reeds, so the pond and the stream have none at the waterline.
- Studio takes a second to register the street's 50,000 placed plants when they all load at once; check it in the real
  game, where they stream in.
- The Suburbs loads to 448 studs; CLAUDE.md's target for raids is 512 to 768. The owner's call after the frame rate test.
- The log textures are soft at 5 studs.
- A lookout in the tower can be shot from only 7 of 72 directions, all from 250 studs or more. The rule
  wants the best view to be the most exposed one.
- The six new sky pictures (assets/textures/sky) are made but not uploaded: Config/Sky SKYBOX still names the old ones.
- Cinder and ballast stand on base materials with 0.8-stud lumps; the garages' floors use old asphalt for that.
- The plant kit has no fruit trees; the yards and dachas need them.
- The farm's tractor in the layout has no model yet.
- The shop is dark away from its windows at midday; judge it again once the real shadows are in.
- The cooperative's alleys look bare beyond 40 studs: more weeds at the feet of the walls.
- The staged test place shows the ground as a mesh stand-in, because terrain can't show a map held in
  memory. Check the real ground once the twelve maps are imported.
- Weeds along the garage doors are thinner than in the reference photo (coop_alley_tula_summer).
- Nothing moves in the test piece yet: chimney smoke, crows and the scavenger camp come with the rest of the zone.
