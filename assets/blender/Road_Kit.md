# Road kit

The wear, drainage, kerbs, broken walks, signs and signals that `RoadDressing` lays on the road network (design `docs/superpowers/specs/2026-12-09-environment-overhaul-design.md` §6.3). Everything here is original and built by scripts in this repo.

## Rebuilding
1. `python assets/textures/build_road_tex.py`: the road markings and the two soft stains (`assets/textures/road/Stain_Oil.png`, `Stain_Tyre.png`). `python assets/textures/build_sign_tex.py`: the weathered sign faces and their aluminium back (`Signs.png`, `Signs_Rough.png`, a 4 x 4 atlas of 512 cells). Upload these as images; their ids live in `scripts/studio/import_road_kit.luau`.
2. `blender -b --factory-startup --python assets/blender/scripts/build_road_kit.py -- .`: exports `assets/export/Road_Kit.fbx`, writes `src/shared/Config/RoadKitLayout.luau` (each piece's footprint and the hole it needs in the bed) and renders previews to `assets/blender/previews/road/`. It prints each piece's triangles and stops if one is over 3,000.
3. In Studio, File > Import the FBX at scale factor 0.01 with Upload to Roblox on. If the dialog's Import button doesn't respond, close it with Escape and press Start Import in the Import Queue; the upload takes a minute or two before the row turns green. If it comes in at the wrong scale, don't upload again: `workspace.Road_Kit:ScaleTo(8 / workspace.Road_Kit.KerbStraight_Stone.Size.Z)` (the kerb run is 8 long). Run `scripts/studio/import_road_kit.luau` in the command bar and save the selected `RoadKit` folder over `assets/roblox/RoadKit.rbxm`.

## What's in it
| Piece | What it is | Hole in the bed | Triangles |
|---|---|---|---|
| `RoadPotholeS`, `M`, `L` | 2.5, 4 and 6 studs across: a ragged lip of the bed's own surface, a crumbled rim, a bowl of exposed aggregate 0.36-0.45 deep; a puddle in the largest | square, size + 0.9 | 776-1,096 |
| `RoadBroken` | 8 across by 12 along: asphalt broken into blocks along its cracks, more missing toward the middle, sub-base showing, a puddle in the low corner | 8 x 12 | 1,430 |
| `RoadPatch` | a cut patch of newer asphalt 0.03 proud, its edge sealed with tar | | 358 |
| `RoadCrackA`, `B`, `C` | tar-sealed crack runs with branches | | 132-208 |
| `RoadTyre`, `RoadOil` | soft stains (alpha) | | 2 each |
| `RoadDrift` | leaves, grit and twigs against the kerb | | 184 |
| `RoadManhole` | cast-iron cover and frame in a dished, tar-ringed lip | 3.2 square | 1,196 |
| `RoadDrain` | gully grating in a concrete frame at the kerb | 1.8 x 2.9 at the kerb | 258 |
| `RoadInlet` | a 4-stud kerb stone with an inlet slot and an iron hood | | 98 |
| `KerbStraight` | two chamfered stones, 8 long | | 41 |
| `KerbCorner` | a squared corner stone with a rounded arris | | 89 |
| `KerbBroken` | a stone kicked out and tilted, its concrete haunch and soil showing | | 435 |
| `KerbDropped` | a dropped kerb with a concrete apron down to the road | | 100 |
| `WalkHeave` | a sidewalk slab split and tented up by a root | | 382 |
| `WalkTreeGrate` | an iron tree grate lifted on one side, a flared trunk through it and roots across the slabs | | 1,478 |
| `SignStop`, `SignYield`, `SignSpeed`, `SignNoEntry`, `SignOneWay` | a galvanized post with a plate cut to its shape: bleached reds, grime and rain streaks, peeled to the aluminium, rust weeping from the bolts | | 60-164 |
| `…Bent` | the same, spun on its post and folded over at the knee toward the road | | 60-164 |
| `…Fallen` | snapped at the base, a torn stub left standing, the rest face-up along the sidewalk | | 72-176 |
| `StreetBlade` (and `Bent`, `Fallen`) | a post with a cap bracket holding two blades, `Name1` (along the road) and `Name2` (across); the blades are Parts lettered where they're placed | | 84-96 |
| `SignalDead` | the benchmark's mast-arm signal, dark: two heads on the arm, one on the pole, the walk box and the controller cabinet on its plinth | | 498 |
| `SignalHanging` | the same with the far head sheared off its hanger, dangling twisted on its cable | | 518 |

## Conventions
- A piece's origin sits on the road's top (walks on the sidewalk's), and it faces -Z along the road. `RoadKitLayout` gives footprints and holes as `a` (along, the piece's Z) and `b` (across, its X).
- Edge pieces (`Kerb*`, `RoadDrain`, `RoadInlet`, `RoadDrift`) have the kerb face at X = 0 and the sidewalk on +X; `KerbCorner`'s sidewalk is the +X, +Z quarter. Sidewalks behind a kerb run sit back by the kerb's 0.9-stud width so a kicked or tilted stone shows.
- A `Bed` mesh takes the bed's Material, MaterialVariant and Color where it's laid. MeshParts tile MaterialVariants by studs like Parts, so the lip matches the road round it.
- Asphalt-family meshes use the road's MaterialVariants (tinted); stones, concrete, iron, bark and the slab tops use SurfaceAppearance sets. Puddles are their own `Puddle` mesh so wet weather can find them. Nothing collides; the dresser lays colliders.
- Signs, signals and blades are edge pieces too: they stand on the sidewalk 1.4 (signs) or 1.6 (masts) behind the kerb face, plates facing -Z at oncoming traffic, mast arms reaching over the road (-X). `RoadKitLayout` gives their `colliders` (boxes for posts, masts and the cabinet; a fallen sign has none) and a blade's `names` (`Name1`, `Name2`). Each name plate has a `Front` and a `Back` SurfaceGui whose `Text` label takes the street's name.
