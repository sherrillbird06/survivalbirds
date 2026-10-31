# Benchmark street

One Downtown crossing and the block north of it, built to set the quality bar before anything spreads across the map. The target is the user's two images: the foggy brick street and the overgrown intersection. Everything here is original and built by scripts in this repo.

It replaces the generated city only inside `Config/Benchmark.CLEAR`. Set `Benchmark.ENABLED = false` to get the old block back. The fog and light in `Config/WorldLook` apply to the whole map.

## Rebuilding
1. `python assets/textures/build_benchmark_tex.py`: tiling PBR sets and atlases in `assets/textures/benchmark/`. Upload them; the ids live in `scripts/studio/import_benchmark.luau`.
2. Run `assets/blender/scripts/build_benchmark.py` in Blender (see its docstring). It exports `assets/export/Benchmark.fbx` and writes `src/shared/Config/BenchmarkLayout.luau` (colliders and panes).
3. In Studio, import the FBX at scale factor 0.01 with Upload to Roblox on, run `scripts/studio/import_benchmark.luau` in the command bar, and save the selected model over `assets/roblox/Benchmark.rbxm`.

## What's in it
- **Tenement (red brick, stone hoods):** real holes in the wall with 1.25-stud reveals, a dark room behind each window, sash frames with an offset upper sash, stone architraves with cornice caps and bracketed sills, a plinth, a belt course, a dentilled roof cornice, a stoop and a recessed door.
- **Window conditions:** clean, grimy, cracked, holed, boarded and missing, weighted by a building's neglect. Curtains have folded geometry; blinds are individual slats.
- **Tenement 2 (brown brick, flat lintels):** plainer, taller, more neglected.
- **Office (post-war concrete):** board-formed piers, set-back spandrels, ribbon steel windows, a glazed lobby.
- **Warehouse (brick loft):** full-height piers and big steel windows.
- **Shop:** a walk-in room with shelves, breakable display panes, a recessed entry with a door left ajar, and an old painted sign.
- **Street:** curved stone kerbs, paver sidewalks, zebra crossings, stop bars, double yellow lines, sealed cracks, tar patches, manholes, tree pits.
- **Street furniture:** mast-arm signals with visors, walk signals, utility poles with crossarms, insulators and a transformer, sagging wires, lamps, a hydrant, wire bins.
- **Five wrecks:** lofted bodies, glass, wheels and dark cabins, placed as if abandoned.
- **Planting:** trees with forked limbs and leaf sprays on the twigs; grass and ferns where dirt collects (wall feet, gutters, tree pits, round wrecks); ivy climbing from the foot of a wall.

## Budget
About 126k triangles in 139 meshes for one crossing and block, far too many to repeat as they are. A map-wide version has to reuse the bay and street pieces as instances and use simpler facades for distant buildings.
