# P1 sculpt pipeline smoke test: plan

**Goal:** prove in `blender -b` that a scripted dense mesh bakes faithfully onto a clean game mesh.
**Spec:** sculpted-buildings.md sections 1.1-1.5 (1.4 is this job) and 6; finish-queue.md Job P1.
**Run:** natively in one session, then STOP for the owner.

**Files**
- `assets/blender/scripts/env_sculpt_lib.py`: pipeline stages, bake, proof renders, checks T1-T6.
- `scripts/sculpt_smoke.py`: the two test pieces only. `-- plank` or `-- corner` runs one of them.
- `assets/blender/textures/source/`: raw_plank_wall, damaged_plaster, overcast HDRI. `docs/CREDITS.md`.
- `docs/references/sculpt/` (frames, sources.md), `docs/previews/sculpt/` (sheets, printed numbers).

**Constraints:** no sculpt-mode operators; nothing in `src/`; no Studio; 1024 maps at 128 px/stud +-25%;
OpenGL normals; dense piece under 2 M triangles; a failed operator goes to `docs/final-touch-up.md`.

**Tasks**
1. Low mesh: base, shape-changing damage, bevel 0.03 x 2, weighted normals, triangulated, own unwrap.
   Check: T1 finds no failing edge, T6 density in band.
2. Dense mesh: SIMPLE subdivision, boolean chips, scan displacement, noise relief, masks.
   Check: triangle count, attributes present.
3. Bake NORMAL, COLOR, ROUGHNESS and masks with a measured cage. Check: seconds per pass, T3, T4.
4. Cycles pairs under the overcast HDRI, side-by-side sheet. Check: T5, and look at every image.

**Likely to bite:** rays that miss (black texels); thin board hit through its far side; displacement fins
at convex corners; scan midlevel that isn't 0.5; a green channel that is flipped.
