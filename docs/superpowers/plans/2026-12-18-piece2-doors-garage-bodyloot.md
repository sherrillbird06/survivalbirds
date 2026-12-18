# Piece 2 finish: front doors, garage leaves, body loot

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** The press-E clips piece 2's prompt still lacked: a house's front door (push, pull), a
steel garage leaf (push, pull) and going through a body, with Config slots, marks and specs.

**Architecture:** Five new Move2 clips in `assets/blender/scripts/piece2_clips.py`, exported as JSON
and built to .rbxm (bob uploads). Config: `Clips.DOORS` + `Clips.doorClip(kind, pushes)` replace
INTERACT push/pull; `Clips.INTERACT.body`; `Interact.MARKS` for each clip. No world prompt is wired:
the street has no openable front door, no garage and no bodies yet (docs/final-touch-up.md).

**Tech stack:** Blender 5.2 bpy (background), Luau strict, Rojo, Spec.T.

**Spec:** bob, 2026-12-18: "Finish piece 2" (via the slice session): the house front doors, the garage
doors and body loot, to the standard of the video-referenced loops; notes in
`docs/references/slice/animation-video-notes.md`; renders and the upload list at the stop.

## Global constraints

- PC and console first; no look reviews (bob judges the look); keep roblox-reviewer before commit.
- bob imports and uploads; never upload. Don't commit build/. Don't start piece 3.
- Setting: Soviet steel double swing garage doors with a bolt or hasp, never roll-up doors.
- Clips: anticipation, action, settle; priority Action; regions STILL_BOTH; ids "" until uploaded.

## Review focus

1. A kneeling clip whose pelvis floats: the floor-lift loop can run away (check the hold height).
2. A pulled leaf sweeping through the body's feet: both feet must leave its arc.
3. A hand target out of reach while weighted 1 (tip-to-target over ~0.6).
4. A kind passed to `doorClip` that has no clips (typed `DoorKind`, so the checker refuses it).
5. Marks whose act or window falls outside the clip's length (MoveClips spec).

### Task 1: references

- [x] Dense frames of the TLOU2 door moments, RDR2 body looting, Soviet garage leaves and bolts;
      notes and key frames saved.

### Task 2: specs red

- [x] MoveClips.spec: `doorClip` for gate/house/garage both ways, every DOORS clip has MARKS,
      `INTERACT.body == "LootBody"`. Red: luau-lsp "Key 'doorClip' not found".

### Task 3: clips

- [x] `house_door(pushing)`, `garage_push()`, `garage_pull()`, `loot_body()` in CLIPS;
      `piece2_clips.py -- check` prints PIECE2 CHECK ok; hand tips within reach; feet home.

### Task 4: Config green

- [x] Clips REGIONS, PRIORITY_OF, BODY, DOORS, doorClip, INTERACT.body, MOVE_TAIL.LootBody;
      Interact.MARKS for the five; InteractController uses `doorClip("gate", pushes)`.
- [x] `bash scripts/check.sh` → "All checks passed."; Studio specs 0 failed.

### Task 5: export, build, render, leftovers, review, commit

- [x] JSON export, `tools/clips_to_rbxm.py`, `piece2_preview.py` renders to docs/previews/piece2.
- [x] final-touch-up entries; roblox-reviewer; verification; commit.

## Done along the way

- Review focus 1 found in two existing clips: Pickup and OpenPack held their hips 0.5 and 1.45 studs
  over the kneel; their front foot now lands 0.55 ahead. Both re-exported.
- Code review: DOORS typed per kind (a kind with no clips no longer type-checks), LootBody acts on
  its Grab marker, LootBody added to the kneel-rise spec; the wiring notes went to final-touch-up.
