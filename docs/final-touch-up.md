# Final touch-up

Things noticed and not fixed, to clear in the slice's final pass (after piece 3), or sooner if the
owner asks. Newest piece first. Each line says what is wrong and, where known, the fix.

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
