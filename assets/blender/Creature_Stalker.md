# Longshank (stalker)

Built entirely by `scripts/build_stalker.py` on the shared `scripts/creature_lib.py` (headless Blender 5.2):
`blender -b --factory-startup --python assets/blender/scripts/build_stalker.py -- .`

## Lore
Something that used to be a person, stretched by years in the dark tunnels. Longshanks are
eyeless and hunt by the sound of footsteps and breath. They never rush a victim that's watching
them; they wait at the edge of a flashlight beam until it looks away.

## Silhouette and anatomy
About 7.5 studs tall and hunched: arms that hang past the knees and end in long hooked claws,
digitigrade legs, a narrow chest, a long skull with a split jaw and sensory pits instead of eyes,
and a ridge of spurs down the spine. Pale, blotched skin.

## Weak points
- **Head**: headshot multiplier; it sits high, so it's the easiest headshot of the creatures.
- No armor: 240 health, but every hit counts in full.
- Watching it is a defence in itself: it won't strike while you face it unless it's within 8 studs.

## Behaviour (brain `Stalker`)
Keeps to a slot about 20 studs behind its prey, about 40° off the prey's back, changing sides after each
strike. When the prey looks away, or if the prey comes within 8 studs, it lunges (22-stud range,
26 damage), then slips back into the dark on the other flank. Never flees. Found in the Eastside
metro station and, at night, on downtown streets (one or two at a time).

## Drops
Mutant glands, bone shards, a gear roll, and rarely an Ashbreaker (loot table `Stalker`).

## Asset budget
| LOD | Triangles |
|---|---|
| LOD0 | ~10.1k |
| LOD1 | ~5k |
| LOD2 | ~2.2k |

21 bones (Root, Hips, Spine, Chest, Neck, Head, Jaw, and Thigh/Shin/Meta/Foot and
UpperArm/ForeArm/Hand per side), 1024² PBR set in `assets/export/textures`, 11 actions: Idle, Walk,
Run, AttackSlash, AttackLunge, HitReact, Stagger, DeathForward, DeathSide, Climb, Leap.

## Roblox import (done; repeat after re-running the build script)
1. Studio > Import 3D > `assets/export/Creature_Stalker_LOD0.fbx`. Rig type Custom, Scale Unit Stud
   with **Scale Factor 0.01**, Upload to Roblox on.
2. Delete the importer's InitialPoses, AnimationController and AnimSaves; rename the model `Stalker`
   and the MeshPart `Body`; save it as `assets/roblox/Creatures/Stalker.rbxm`.
3. Regenerate the clips with
   `blender -b assets/blender/Creature_Stalker.blend --python assets/blender/scripts/export_creature_animations.py -- . Creature_Stalker Stalker`
   (writes `src/shared/Animations/Stalker.luau`).
