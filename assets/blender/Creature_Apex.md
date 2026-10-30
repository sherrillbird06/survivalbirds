# Skyharrow (winged apex predator, world boss)

Built entirely by `scripts/build_apex.py` on the shared `scripts/creature_lib.py` (headless Blender 5.2):
`blender -b --factory-startup --python assets/blender/scripts/build_apex.py -- .`

## Lore
Survivors say it was a vulture once. Now it has a 26-stud wingspan and nests on whatever stands
tallest, and it has learned that people on open ground are easy prey. It doesn't eat what it
catches right away: it carries prey up and lets it fall.

## Silhouette and anatomy
A gaunt flier: leathery red-brown membranes stretched between three long wing fingers, a
hooked wrist claw, a long neck and a narrow skull with a swept-back crest of horns and glowing
amber eyes, a split jaw lined with teeth, hooked talons for snatching, dorsal spikes, and a
whip tail ending in a bony blade.

## Weak points
- **Head**: headshot multiplier. It's small and moving, but exposed during swoops.
- **Crash windows**: every 25% of its health lost, it crashes to the ground for 6 seconds.
  That's the time to unload on it.
- **Breaking free**: 350 damage to it while it carries someone makes it let go early (lower,
  so a shorter fall).

## Behaviour (`ApexService`)
- **Roosting**: one per server. It perches on the highest point at one of six roosts (downtown,
  the financial towers, the stadium, the hospital, the Contested Zone, the fallen tower) and
  watches 220 studs around it.
- **Hunting**: prey in sight makes it roar and take off. It circles 45 studs above the prey and
  swoops every 5–9 s if the dive is clear.
- **Swoops**: a swoop that reaches the prey either rakes it (30 damage) or snatches it (15). Snatched
  prey is carried 40 studs up for 2.5 s and dropped, taking fall damage by the height (about 30
  from full height).
- **Roaming**: with nothing to hunt for 15 s it flies to another roost. Idle at a roost, it moves to
  the one nearest a random player every few minutes.
- **Spawning**: the first one appears 60 s after the server starts; after a kill, the next one 20 minutes later.

## Drops
Four rolls on loot table `Apex` for everyone who hurt it: Skyharrow Talons (crafting/trophy),
high-rarity gear, mutant glands, and a small chance of the Ashbreaker exotic.

## Asset budget
| LOD | Triangles |
|---|---|
| LOD0 | ~8.6k |
| LOD1 | ~4.3k |
| LOD2 | ~1.9k |

25 bones (Root, Hips, Spine, Chest, Neck, Head, Jaw, Tail1-2, and per side UpperArm, ForeArm,
FingerA-C, Thigh, Shin, Talon), 1024² PBR set, 12 actions: Idle (hover), Walk (cruise), Run (glide),
AttackSwoop, AttackGrab, AttackBite, Roar, HitReact, Stagger, Perch (held pose), DeathSide,
DeathForward. Wing membranes are two-sided meshes whose vertices are each pinned to one wing
bone, so they stretch as the wing bones move.

## Roblox import (done; repeat after re-running the build script)
1. Studio > Import 3D > `assets/export/Creature_Apex_LOD0.fbx`. Rig type Custom, Scale Unit Stud
   with **Scale Factor 0.01**, Upload to Roblox on.
2. Delete the importer's InitialPoses, AnimationController and AnimSaves; rename the model `Apex`
   and the MeshPart `Body`; save it as `assets/roblox/Creatures/Apex.rbxm`.
3. Regenerate the clips with
   `blender -b assets/blender/Creature_Apex.blend --python assets/blender/scripts/export_creature_animations.py -- . Creature_Apex Apex`.
