# Ashjaw (pack hunter)

Built entirely by `scripts/build_pack_hunter.py` (headless Blender 5.2):
`blender -b --factory-startup --python assets/blender/scripts/build_pack_hunter.py -- .`

## Lore
Feral dogs that survived the first spore seasons lost their fur, their sight dimmed to milky
pinpoints, and their jaws kept growing. Ashjaws hunt by sound and smell in packs of four to
eight, mostly at night. The alpha's howl carries for blocks and pulls nearby packs in.

## Silhouette and anatomy
Wolf-sized (about 6 studs long, 3.2 at the shoulder), hairless and emaciated: deep chest over a
wasted waist, a long tapered muzzle with ragged teeth top and bottom, bony dorsal plates along
the spine, digitigrade hind legs and a whip tail.

## Weak points
- **Head**: headshot multiplier, small and always moving.
- **Waist**: the thinnest part of the body; gear talents can target it later (staggers on hit).
- Low health makes it break and flee, which exposes its back.

## Behaviour
Circles its target at about 14 studs with the pack spread evenly around it, then members take
turns lunging (at most two at once) before falling back into the circle. The first to spot prey
howls, calling other packs within about 120 studs.

## Drops (M4 loot tables)
Mutant glands (crafting and quests, brief §4.1 "Collect 5 mutant glands"), bone shards, and
rarely a jaw trophy.

## Asset budget
| LOD | Triangles |
|---|---|
| LOD0 | ~9.7k |
| LOD1 | ~4.8k |
| LOD2 | ~2.1k |

23 bones (Root, Hips, Spine, Chest, Neck, Head, Jaw, Tail1-2, 7 per leg pair side), 1024² PBR set
(Color, Normal, Roughness, Metalness) in `assets/export/textures`, 11 actions: Idle, Walk, Run,
AttackBite, AttackSwipe, HitReact, Stagger, DeathSide, DeathForward, Howl, Leap.

## Roblox import (done; repeat after re-running the build script)
1. Studio > Import 3D > `assets/export/Creature_PackHunter_LOD0.fbx`. Rig type Custom, Scale Unit
   Stud with **Scale Factor 0.01** (Blender writes the FBX in centimeters), Upload to Roblox on.
   The importer uploads the mesh and the Color/Normal/Roughness maps and builds the SurfaceAppearance.
2. Delete the importer's InitialPoses, AnimationController and AnimSaves; rename the model
   `PackHunter` and the MeshPart `Body`; then Explorer > Save / Export > Save to File >
   `assets/roblox/Creatures/PackHunter.rbxm` (synced to `ReplicatedStorage.Assets.Creatures`).
3. Animations need no upload: re-run
   `blender -b assets/blender/Creature_PackHunter.blend --python assets/blender/scripts/export_pack_hunter_animations.py -- .`
   to regenerate `src/shared/Animations/PackHunter.luau`, which the client `CreatureAnimator` plays.
