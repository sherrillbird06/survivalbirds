# Siltmaw (river leviathan)

Built entirely by `scripts/build_leviathan.py` on the shared `scripts/creature_lib.py` (headless Blender 5.2):
`blender -b --factory-startup --python assets/blender/scripts/build_leviathan.py -- .`

## Lore
Something long and blind lives in the river that runs through the city. Divers who went after
sunken caches stopped coming back years ago. Now nobody swims; they take the bridges and the
fallen tower.

## Silhouette and anatomy
An eel-like serpent about 44 studs long: a broad blunt head with a hinged lower jaw full of
hooked teeth, milky pin eyes and trailing barbels, paddle fins behind the head, a ridge of bony
plates down the back, and a vertical tail fin. Dark green-grey and mottled.

## Weak points
None: it's an environmental hazard, not a fight. It isn't a combatant: shots pass through it, and
neither factions nor creatures hunt it. The counterplay is to stay out of the water, or get out fast.

## Behaviour (`LeviathanService`)
- **Patrolling**: one serpent per river reach (the channel from the dam through downtown, and the
  arm east to the sea). It cruises 8 studs down, out of sight.
- **Hunting**: anyone swimming in its reach within 180 studs draws it. It closes at speed just
  under the surface, with its dorsal ridge breaking the water as the warning.
- **Attacking**: the first time it reaches a swimmer it rears up with a roar ("SOMETHING IN THE
  WATER: GET OUT"), then bites for 40 every 2.5 s.
- **Giving up**: a swimmer out of the water for 2 s is let go; it dives and goes back to patrolling.

## Drops
None: it can't be killed.

## Asset budget
| LOD | Triangles |
|---|---|
| LOD0 | ~4.9k |
| LOD1 | ~2.5k |
| LOD2 | ~1.1k |

14 bones (Root; Spine3 to Spine1, Neck, Head, Jaw forward from the middle; Spine4 to Spine6,
Tail, TailFin backward; FinL/R), 1024² PBR set, 8 actions: Idle, Walk (swim), Run (fast swim),
AttackBite, Emerge, Dive, HitReact, DeathSide. Swimming is a travelling yaw wave down the spine.

## Roblox import (done; repeat after re-running the build script)
1. Studio > Import 3D > `assets/export/Creature_Leviathan_LOD0.fbx`. Rig type Custom, Scale Unit
   Stud with **Scale Factor 0.01**, Upload to Roblox on.
2. Delete the importer's InitialPoses, AnimationController and AnimSaves; rename the model
   `Leviathan` and the MeshPart `Body`; save it as `assets/roblox/Creatures/Leviathan.rbxm`.
3. Regenerate the clips with
   `blender -b assets/blender/Creature_Leviathan.blend --python assets/blender/scripts/export_creature_animations.py -- . Creature_Leviathan Leviathan`.
