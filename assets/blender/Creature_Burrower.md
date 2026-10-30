# Delver (burrower / ambusher)

Built entirely by `scripts/build_burrower.py` on the shared `scripts/creature_lib.py` (headless Blender 5.2):
`blender -b --factory-startup --python assets/blender/scripts/build_burrower.py -- .`

## Lore
Something pale lives under the metro. Delvers dig through the old service ducts and the soft fill
under the tunnels, and they feel footsteps through the floor. Nobody has seen one coming.

## Silhouette and anatomy
A hunched, hairless digger about 6.5 studs long: a heavy chest over two huge shovel-clawed
forelimbs, short hind legs, a blind wedge head ending in a ring of pink feeler tendrils, a
knobbly ridge down its back, and a naked tail. Pale, blotched skin; no eyes at all.

## Weak points
- **Head**: headshot multiplier.
- 160 health and no armor; it digs away once it's down to half health, so finish it fast.
- **It feels, it doesn't see**: buried, it reacts to anyone within 22 studs of its spot, so moving
  through tunnels quickly means fewer chances for it to surface.

## Behaviour (brain `Burrower` in `CreatureService`)
- **Buried**: it lies 12 studs under the ground or the tunnel floor, unseen and unhittable.
- **Bursting out**: when prey comes within 22 studs of its spot, it bursts out 4–6 studs from the
  prey in a cloud of dust (12 damage to anyone right beside it). Then it fights like a pack
  creature: circling, and lunges for 18.
- **Digging away**: after 14 s above ground, or once when it drops to half health, it digs down,
  then resurfaces beside its prey 2.5–5 s later.
- **Spawns**: groups of one to three, in the three metro tunnels between stations, and in the
  rubble east of the fallen tower.

## Drops
Loot table `Burrower`: mutant glands, bone shards, a gear roll.

## Asset budget
| LOD | Triangles |
|---|---|
| LOD0 | ~3.0k |
| LOD1 | ~1.5k |
| LOD2 | ~0.7k |

16 bones (Root, Hips, Spine, Neck, Head, Tail, and UpperArm/ForeArm/Claw and Thigh/Shin per
side), 1024² PBR set, 11 actions: Idle, Walk, Run, AttackSwipe, AttackLunge, HitReact, DeathSide,
DeathForward, BurrowIn, BurrowOut, Leap.

## Roblox import (done; repeat after re-running the build script)
1. Studio > Import 3D > `assets/export/Creature_Burrower_LOD0.fbx`. Rig type Custom, Scale Unit
   Stud with **Scale Factor 0.01**, Upload to Roblox on.
2. Delete the importer's InitialPoses, AnimationController and AnimSaves; rename the model
   `Burrower` and the MeshPart `Body`; save it as `assets/roblox/Creatures/Burrower.rbxm`.
3. Regenerate the clips with
   `blender -b assets/blender/Creature_Burrower.blend --python assets/blender/scripts/export_creature_animations.py -- . Creature_Burrower Burrower`.
