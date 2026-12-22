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
