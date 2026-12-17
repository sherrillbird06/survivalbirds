# Terrace upstairs (job 1) Implementation Plan

> **For agentic workers:** executed inline (owner's instruction: do job 1 in this session, then stop).

**Goal:** Every upstairs search spot in the terrace plan (TownTerrace, -Damaged, -Ruin) is walkable
from its stair head, and HouseReach.spec is green.

**Architecture:** The house kit is generated. `assets/blender/scripts/build_town.py` (plan, stair,
partitions), run through `build_houses.py` (terrace pairs), writes the meshes, the textures and
`src/shared/Config/TownLayout.luau`. The fix goes in the generator and is regenerated, never
hand-edited.

**Tech Stack:** Blender 5.2 (background bpy), Luau strict specs run in Studio Edit.

**Spec:** docs/reference-pack.md, SHEET: JOB 1, THE HOUSE UPSTAIRS.

## Root cause

A hall runs between partitions `xa` and `xb`. The 3-stud stair sits against `xb` with its
balustrade 0.1 outside it. In a terrace unit (half-width 8.5) the hall is 4.23 studs between
partition centres, which leaves 0.58 studs between the balustrade and the `xa` partition. A 2-stud
body can't leave the 3 x 1.65 stair head. In every other plan that gap is 3.8.

## Global Constraints

- Only the terrace plan changes. Every other asset's meshes, textures and TownLayout entries stay
  byte-identical (the global `rng` must draw the same sequence).
- Doorway at least 4 wide x 7.5 tall (DW 4.0, DH 7.6 already).
- No second way into the house; no ladders or teleports; no HipHeight change.

## Task 1: a way off the stair head (terrace only)

**Files:** Modify `assets/blender/scripts/build_town.py` (`House.__init__`, `plan`, `partitions`) and
`assets/blender/scripts/build_houses.py` (`terrace` passes `narrow=True`; the fences' rng restore).
Regenerated: `src/shared/Config/TownLayout.luau` (full build, `scripts/merge_colliders.py`, stylua),
`assets/export/houses/Houses_TownTerrace.fbx`, `assets/textures/houses/TownTerrace*_Inside{,2}.png`.
Uploaded and re-imported: model 135353831224588 revision 3, six new interior images
(`assets/textures/houses/uploaded.txt`, `scripts/studio/import_houses.luau` OWN),
`assets/roblox/Town.rbxm`.

- [x] Baseline: a full build at HEAD in a scratch worktree, plus merge_colliders and stylua,
      reproduces the committed TownLayout byte for byte.
- [x] Spec red: 325 passed, 3 failed (TownTerrace 0/6, Damaged 1/5, Ruin 0/3 upstairs spots reached).
- [x] `House(..., narrow=False)`. A terrace unit sets it: the upper floor's front-room door in the
      `xa` partition is centred at `yi0 + DW/2 + 0.4`, so it opens off the stair head (4 x 7.6).
- [x] Door alone: 327 passed, 1 failed. The Ruin's bath cabinet sat in a 1.99 gap between the
      chimney breast and a 1.9-tall bath (the upper-floor breast keep is only 0.2 wide). With
      `narrow`, upstairs furniture keeps 2.2 clear in front of and along the breast.
- [x] The door changed how many numbers the terraces draw, which moved the fences that draw after
      them. `TERRACE_DRAWS = 49085` (measured at HEAD with a counting Random) puts the shared stream
      back where the terraces used to leave it before the fences: the fence start state and json
      are identical to HEAD.
- [x] Full build diff: in TownLayout only TownTerrace* COLLIDERS and LOOT change; every other
      asset's json dump is byte-identical; only the six terrace interior textures change.
- [x] Specs green in Studio: 328 passed, 0 failed (329 with the review's guard test).
- [x] Upload, re-import Town.rbxm (the three terrace models only; part counts 42/44/47 as before).
- [x] Walk test in Play at Walk 12 and Crouch 7.
- [x] Check gate, review (roblox-reviewer: nothing blocking; two medium items fixed), verification.
- [ ] One commit.

## Review Focus

- Other house plans changed by an rng shift: every non-terrace TownLayout entry and json dump diffed.
- The doorway's jamb trim clashing with the front wall: the centre keeps 0.4 clear of `yi0`.
- Furniture placed into the new doorway: keep_zone reserves doors.
- The Ruin variant's collapse side cutting the new door: the spec covers all three variants.
- The terrace ground floors: NOT unchanged. Every terrace unit and state shares one rng stream, so
  the new door re-rolls the terraces' furniture and the cross-partition door gaps on both floors.
  Ground floor checked with FloorReach from each front door: both stair feet still reached in all
  three states, as at HEAD.
- `TERRACE_DRAWS` is a measured constant: change the terrace build again and it must be re-measured.
  `FENCE_PROBE` (the stream's next 64 bits as the fences start) makes a full build stop if it is wrong.
- HouseReach finds its houses by their stairs; a guard test fails if a two-storey family loses them.
