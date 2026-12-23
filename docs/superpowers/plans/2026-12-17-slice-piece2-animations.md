# Slice piece 2: animations in the slice street — Implementation Plan

> **For agentic workers:** executed inline (owner's instruction: do piece 2 in this session, then stop).

**Goal:** Every move in the slice street plays a clip that meets the SLICE PIECE 2 sheet; every press
prompt there has a character clip and a moving object; the fight's enemy attacks meet the MELEE sheet.

**Architecture:** Clips are keyed in Blender by bpy scripts on the existing `anim_lib`/`body_lib`
(30/60 fps, markers), written to `assets/animations/*.json`, turned into KeyframeSequences by
`scripts/studio/build_clips.luau`, tested in a local Studio playtest under temporary
`KeyframeSequenceProvider:RegisterKeyframeSequence` ids, and handed to the owner to upload. Players'
clips play on their own Animator (ClipController / a new InteractController); NPC attack clips play on
the server Animator and the server opens the hit window on the clip's markers. Object motion (doors,
gates, lids, drawers) runs on clients from server state, timed to the character clip's markers.

**Tech Stack:** Blender 5.2 background bpy, Luau strict (Rojo), Spec.T specs in Studio Edit.

**Spec:** docs/reference-pack.md: SHEET: SLICE PIECE 2, SHEET: MELEE AND ENEMY ATTACK TIMING,
"## Weapon animation", "## Melee, guard and enemy attack timing"; CLAUDE.md "Quality bar".

## Owner decisions (2026-12-17, this session)

- Base: `world/overgrowth` (5804d14). Stand-in street: a real TownTerrace street in release 32's
  Suburbs (piece 1's street isn't built). Garage doors and the garage-roof mantle wait for piece 1
  (docs/final-touch-up.md).
- Doors and gates: hinged open/shut prompts on the slice street only; every other house keeps its
  open doors.
- Clips: tested locally under temporary ids; never uploaded or imported by me. Models: exported with
  import steps, never imported by me.
- PC/console first; no mobile testing; no budgets or frame-time reports; no scored look reviews.

## Global Constraints

- Config/Movement, Melee, Guard, Creatures numbers unchanged (speeds, times, windows).
- Priorities: loops Movement; watch/mask Action; fire/swings Action2; hits Action3; climbs, roll,
  slide Action4. Never Core.
- Fades: 0.15-0.2 between gaits; 0.05-0.1 into a hit or hit reaction; Stop with the same fade.
- Timed moves: AdjustSpeed = clip length / Config time (roll 0.42, slide 0.7, vault 0.42, mantle 0.6).
- Planted foot drift < 0.2 studs at Walk 12 and Sprint 21. Key to first moving frame <= 6 frames.
- Events from markers (FootL/FootR, Hit, Contact, Release, HitStart, HitEnd), not timers.
- Enemy attacks: tell + hit start >= 0.34 s; hit live 2-4 frames; end pose + return >= 0.17 s.
- Prompt hold times and reach unchanged (Search 1 s/8, pack 0.6 s/8, pick up 0/PROMPT_DISTANCE).

## Review Focus

- A prompt hold cancelled half way: the clip stops (same fade) and the object closes back.
- Death or respawn mid-clip: no orphan tracks, movers left half open, or hit windows.
- Another player's clip arriving by id: InteractController/Pose know it by `Clips.nameOf`.
- An NPC killed or staggered between tell and HitStart: no damage lands.
- A marker that never fires (throttled animator): the hit window and the object motion still end.

## Tasks

1. **Stand-in street and measurement.** Open release32_Suburbs in a fresh Studio, sync this branch,
   pick a TownTerrace lot (neighbours, picket gate, a 4-7.5 stud ledge). `Config/Slice.luau`
   (street box, `Slice.contains(pos)`), specced. `Util/FootSlide.luau` (`planted drift` from
   per-frame foot samples), specced. `scripts/studio/measure_moves.luau`: per-frame foot drift and
   key-to-motion frames on the client.
2. **Idle, walk, sprint, crouch walk.** Measure the existing layer/loops; fix only what fails.
3. **Roll and slide clips** (`roll_slide_clips.py`): Body_Roll (Action4), Body_Slide (Action4), wired
   through `MovementController.ActionStarted` and `Clips.forMove`; Movement.ANIMATIONS filled.
4. **Vault and mantle.** Measure the existing clips over the garden fence and the ledge.
5. **Draw/holster, aim/fire, reload, melee combo, critical, block, parry.** Measure; fades into the
   guard's hit beats 0.06.
6. **Getting hit** (`hit_clips.py`): Body_HitLight, Body_HitHeavy (Action3, fade 0.06) from HitSeq.
7. **Enemy attacks** (`npc_attack_clips.py`): Npc_Cut, Npc_Heavy, Npc_Claw with WindupStart,
   HitStart, HitEnd, RecoverEnd; `Util/EnemyAttack.luau` (phases from Config, minimums), specced;
   Agent.tryStrike plays the clip on the tell, starts only in range, facing and with a clear swing,
   and damages once inside HitStart..HitEnd.
8. **Interactions.** List every prompt in the street. Clips (`interact_clips.py`): Search (low, mid,
   pull), Pickup, OpenPack, DoorPush, DoorPull with Contact/Release markers. `InteractController`
   plays them on hold begin, stops on cancel. `Util/Mover.luau` (hinge/slide pose at t), specced.
   Server: LootService marks a searched container `Opened`; `DoorService` (slice only) owns door and
   gate state and the leaf collider. Movers: gates (FenceGate model) swing; door leaves and furniture
   fronts need separate meshes from build_town.py (export + import steps).
9. **Leftovers** into docs/final-touch-up.md (the log-house FBX item and anything not fixed).
10. **Gate:** `bash scripts/check.sh`, specs green in Studio, roblox-reviewer, verification. Commit.
