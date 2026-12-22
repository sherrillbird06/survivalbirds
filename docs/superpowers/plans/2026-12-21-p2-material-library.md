# P2 material library, test piece: plan

**Goal:** plank trim, marble and wall tile baked as shared sheets, shown on a 1-stud cube and cylinder.
**Spec:** finish/finish-queue.md Job P2; sculpted-buildings.md 1.5, 2.3, 3, 6; SHEET: ART DIRECTION.
**Status:** task 1 done. Nothing is built or baked yet: start at task 2. STOP for the owner after task 5.

**Files**
- `assets/blender/scripts/material_lib.py`: sheet fields, dense mesh, 2048 to 1024, checks, swatch render.
- `scripts/bake_materials.py`: the three sets; `-- plank`, `-- marble`, `-- tile` runs one.
- `assets/blender/textures/materials/`: Color, Normal, Roughness, Metalness at 1024 for each set.
- `docs/previews/materials/`: one swatch sheet and one checks file per set.

**Design**
- Each sheet is 8 x 8 studs = 1024 px at 128 px/stud, baked at 2048 onto a flat plane.
- Heights and masks are numpy fields made with FFT noise, so they wrap round. No detail over 50 waves a stud.
- Dense mesh: a displaced grid under 2 M triangles, padded with 8 wrapped cells on every side.
- Bake with `env_sculpt_lib.bake_set` (size 2048), then area-average to 1024; renormalise the normals.
- Plank: strips along U split by real joints, about 12 face boards 0.45-0.65 wide and 6 edge strips 0.13-0.2.
- Marble: rows of 2x2, 2x1, 2x1, 1x1, 1x1 slabs, then four 0.5-high courses. Joints 0.02 deep, 1 slab in 6
  cracked, chipped arrises, roughness 0.15-0.3, scuffed lowest courses.
- Tile: pitch 0.5 stud, 16 x 16. Top 9 rows cream, bottom 7 (3.5 studs) a dark grey-green dado, chipped.
  Grout 0.01-0.02 deep, 1-3% missing showing mortar 0.05 deep, streaks running down.

**Tasks**
1. References, sources.md, CC0 scans, CREDITS. Done.
2. material_lib.py and the checks. T4 on the 1024 files: flat mean, blue channel before and after
   limit_tilt, misses and holes, green against the height field, step across the wrap.
3. The three sets. Check: T6 on cube and cylinder; AD-1 on 20 texels and on all; B1 and B6 numbers.
4. Swatch sheets with the references beside them. Look at every image.
5. final-touch-up.md, roblox-reviewer, verification-before-completion, commit, STOP report.

**Watch for**
- The palette breaks AD-1 itself: weathered brown #5B4632 is 45% saturated, rusted metal #7A4A2C 64%,
  dark olive #4A4A2E 38%. Hold the maps under 35% and tell the owner.
- Only 1.3 GB of memory was free on this machine: bake the sets one at a time or check first.
- Marble012's page gives no real size, so its scale is our choice.
