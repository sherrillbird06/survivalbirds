# Shellback (brute)

Built entirely by `scripts/build_brute.py` on the shared `scripts/creature_lib.py` (headless Blender 5.2):
`blender -b --factory-startup --python assets/blender/scripts/build_brute.py -- .`

## Lore
River crabs that kept growing after the spores reached the water. Shellbacks grow a frontal
carapace that stops rifle rounds. They are slow and territorial, guarding a stretch of riverbank or shore.
The glowing sacs on the back are spore glands, and they burst easily.

## Silhouette and anatomy
Low and wide (about 9 studs across the splayed legs, 3.7 tall), rebuilt in the creature pass
(2026-11-25) with `creature_lib` v2:
- **Carapace:** a broad domed back in three ridged bands with a ragged rim, a heavy frontal
  shield standing up like a ram, skirts over the leg roots and a small plate over the head. All
  are curved chitin shells (`lib.shell`), not boxes: dark and lacquered in the hollows, worn pale
  along edges and ridges.
- **Claws:** plated arm and forearm, a swollen palm, a fixed and a hinged finger with blunt teeth.
- **Legs:** six, each segment plated, ending in a dark hooked point, splayed out like a crab's.
- **Body:** soft pale underbody with sculpted abdominal segments and mouthparts (`masses`), and
  mandibles under the shield.
- **Weak spot:** three swollen glowing sacs on the back between paired side plates.

Fine creases and grain are baked from a dense copy into the normal and colour maps, so the game
mesh stays at the budget.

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
| LOD0 | 11.0k |
| LOD1 | 5.5k |
| LOD2 | 2.4k |

23 bones (Root, Body, Head, Abdomen, Tail, Leg/Foot A-C per side, ClawArm/ClawFore/Pincer per
side), 1024² PBR set in `assets/export/textures`, 10 actions: Idle, Walk, Run, AttackSlam,
AttackSwipe, HitReact, Stagger, DeathSide, DeathForward, Rear, Dazed.

## Roblox import (done; repeat after re-running the build script)
Without the Import 3D window (how v2 went in): upload `assets/export/Creature_Brute_LOD0.fbx` as an
Open Cloud Model (asset 88157832276780) and the Color, Normal and Roughness maps as images
(128949880477977, 139060951713845, 118568640671879); insert the model, unlink it, delete
InitialPoses, `ScaleTo(0.01)` (the FBX is in centimetres), name the MeshPart `Body` and add a
SurfaceAppearance with the three maps; serialize it to `assets/roblox/Creatures/Brute.rbxm`.

With the Import 3D window:
1. Studio > Import 3D > `assets/export/Creature_Brute_LOD0.fbx`. Rig type Custom, Scale Unit Stud
   with **Scale Factor 0.01**, Upload to Roblox on.
2. Delete the importer's InitialPoses, AnimationController and AnimSaves; rename the model `Brute`
   and the MeshPart `Body` (the root bone is also called `Body`, so look up bones by class, not by
   name); save it as `assets/roblox/Creatures/Brute.rbxm`.
3. Regenerate the clips with
   `blender -b assets/blender/Creature_Brute.blend --python assets/blender/scripts/export_creature_animations.py -- . Creature_Brute Brute`.
