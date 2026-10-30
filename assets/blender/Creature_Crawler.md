# Gloamcrawler (crawler)

Built entirely by `scripts/build_crawler.py` on the shared `scripts/creature_lib.py` (headless Blender 5.2):
`blender -b --factory-startup --python assets/blender/scripts/build_crawler.py -- .`

## Lore
Cave spiders that bred in the flooded basements and the metro, and grew to the size of dogs.
Their eyes are so starved of light that a torch beam burns them. They swarm in the dark, and one
light sends the whole nest scattering.

## Silhouette and anatomy
Dog-sized (about 4 studs across the legs): an armored front body with a cluster of pale eyes and
hooked mandibles, a swollen ridged abdomen, and eight high-kneed legs. Dusky purple with pale
markings.

## Weak points
- **Light**: a flashlight beam (L) on one makes it recoil and back off for 2.5 s, and it takes
  1.6x damage while lit. A pack can't reach someone who keeps the beam on them, as long as the
  battery lasts.
- 70 health, so any weapon kills one fast. The danger is the swarm (three to five).

## Behaviour (brain `Pack`, `lightShy`)
Circles its prey at 10 studs and takes turns lunging (12-stud range, 10 damage, two at once at most),
like the Ashjaw. Every think tick it checks whether any player's flashlight cone (60 studs, 28°,
with line of sight) covers it; if so it plays `Recoil` and runs 25 studs away from the light.
Found only in the dark: the Medical metro station and the hospital's shell.

## Drops
Gloam Glands (crafting), the odd medkit or gear roll (loot table `Crawler`).

## Asset budget
| LOD | Triangles |
|---|---|
| LOD0 | ~11.1k |
| LOD1 | ~5.5k |
| LOD2 | ~2.4k |

21 bones (Root, Body, Abdomen, MandibleL/R, Leg0-3 and Shin0-3 per side), 1024² PBR set in
`assets/export/textures`, 8 actions: Idle, Walk, Run, AttackBite, Recoil, HitReact, DeathSide, Leap.

## Roblox import (done; repeat after re-running the build script)
1. Studio > Import 3D > `assets/export/Creature_Crawler_LOD0.fbx`. Rig type Custom, Scale Unit
   Stud with **Scale Factor 0.01**, Upload to Roblox on.
2. Delete the importer's InitialPoses, AnimationController and AnimSaves; rename the model `Crawler`
   and the MeshPart `Body`; save it as `assets/roblox/Creatures/Crawler.rbxm`.
3. Regenerate the clips with
   `blender -b assets/blender/Creature_Crawler.blend --python assets/blender/scripts/export_creature_animations.py -- . Creature_Crawler Crawler`.
