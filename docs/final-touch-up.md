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
