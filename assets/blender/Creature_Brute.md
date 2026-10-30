# Shellback (brute)

Built entirely by `scripts/build_brute.py` on the shared `scripts/creature_lib.py` (headless Blender 5.2):
`blender -b --factory-startup --python assets/blender/scripts/build_brute.py -- .`

## Lore
River crabs that kept growing after the spores reached the water. Shellbacks grow a frontal
carapace that stops rifle rounds. They are slow and territorial, guarding a stretch of riverbank or shore.
The glowing sacs on the back are spore glands, and they burst easily.

## Silhouette and anatomy
Low and wide (about 6 studs across the legs, 3.5 tall): a domed thorax under a thick frontal
carapace, two crusher claws with spiked pincers, six jointed legs, eyestalks, and a soft segmented
abdomen with three glowing sacs on top.

## Weak points (hit zones, `Config/Creatures` `hitZones`)
- **Carapace** (front plate): 0.25x damage. Shooting it head-on wastes ammo.
- **Sacs** (on the back): 2x damage. Flank it or bait a charge and shoot it from behind.
- **Head** (eyestalks): headshot multiplier, but it's small and sits behind the carapace.

## Behaviour (brain `Brute`)
Walks in at 7 studs/s. Within 8 studs it rears and slams the ground in front of it
(0.6 s windup, 38 damage in an 8-stud radius). If the prey stays between 12 and 34 studs away, it
charges (`Rear` clip, 32 studs/s, 32 damage on contact) and then recovers for 1.8 s, which gives
an opening to get behind it. 900 health, never flees. Found on the river banks and the shore.

## Drops
Two rolls on loot table `Brute`: Chitin Plates (crafting armor), mutant glands, gear, armor kits.

## Asset budget
| LOD | Triangles |
|---|---|
| LOD0 | ~9.5k |
| LOD1 | ~4.7k |
| LOD2 | ~2.1k |

23 bones (Root, Body, Head, Abdomen, Tail, Leg/Foot A-C per side, ClawArm/ClawFore/Pincer per
side), 1024² PBR set in `assets/export/textures`, 10 actions: Idle, Walk, Run, AttackSlam,
AttackSwipe, HitReact, Stagger, DeathSide, DeathForward, Rear.

## Roblox import (done; repeat after re-running the build script)
1. Studio > Import 3D > `assets/export/Creature_Brute_LOD0.fbx`. Rig type Custom, Scale Unit Stud
   with **Scale Factor 0.01**, Upload to Roblox on.
2. Delete the importer's InitialPoses, AnimationController and AnimSaves; rename the model `Brute`
   and the MeshPart `Body` (the root bone is also called `Body`, so look up bones by class, not by
   name); save it as `assets/roblox/Creatures/Brute.rbxm`.
3. Regenerate the clips with
   `blender -b assets/blender/Creature_Brute.blend --python assets/blender/scripts/export_creature_animations.py -- . Creature_Brute Brute`.
