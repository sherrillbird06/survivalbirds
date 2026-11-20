# Yard and street kit

What makes a suburb lot read as somebody's home gone feral, and its street as one people left
(the brief's step 2). Built by `assets/blender/scripts/build_yard.py`; placed by
`MapService/TownYard` (the lots) and `MapService/Fill` (the streets). Lives in
`ReplicatedStorage.Assets.Yard` (`assets/roblox/Yard.rbxm`).

## What's in it
| Prop | What | Triangles |
|---|---|---|
| YardShed | timber garden shed, shiplap, felt roof, door hanging open, a window | ~470 |
| YardLine | washing line on two T-posts, a sheet, shirts and a towel still pegged out | ~630 |
| YardSwing | rusted A-frame swing set, one seat hanging by a single chain | ~140 |
| YardSlide | ladder, platform, a curved metal chute | ~220 |
| YardTramp | trampoline frame, the mat torn with a flap hanging | ~320 |
| YardPool | above-ground pool, water low and green, dead leaves on it, a step ladder | ~2.2k |
| YardHedge | 8-stud privet hedge grown out, clothed in modelled leaves | ~4.3k |
| YardKennel | dog kennel, a chain lying slack, a bowl | ~110 |
| YardBBQ | kettle barbecue, its lid on the ground | ~220 |
| YardPatio | rusted table and chairs, one tipped over | ~200 |
| YardBike | kid's bike on its side | ~420 |
| YardBin | wheelie bin, lid up | ~90 |
| YardMailbox | post and rounded box, the flag | ~60 |
| YardDrive | concrete driveway in panels, one lifted, cracks | ~50 |
| YardPath | paving slabs gate to door, one missing | ~140 |
| SignStop / SignLean / SignSpeed | street signs (one leaning) | ~40 |
| CrowdBarrier | galvanised pedestrian barrier | ~240 |
| Puddle / PuddleSmall | flat reflective puddles for the gutters | 18 |
| Litter | paper and cans drifted against a kerb | ~150 |

Each prop stands on its origin, front toward the model's -Z. Looks are built-in materials
(`scripts/studio/import_yard.luau`); the hedge and pool leaves use the house kit's leaf atlas.
Shed, hedge, pool, kennel, bins and barriers collide (box); the rest don't.

## Placement
- **Lots** (`Config/TownYard.YARD`): a driveway down the wider side yard with a car left on it,
  the slab path to the door, a mailbox at the gate, bins by the house, a bike in the front yard, a
  hedge along the front fence, and two to four back-garden pieces (shed in a corner, washing line,
  swing set, slide, trampoline, patio set and barbecue by the back door, kennel, now and then a
  pool). The old alpha ivy patches are off: the houses carry modelled ivy.
- **Streets** (`Config/Fill` Suburbs `street`): puddles in the gutters, litter at the kerbs, the
  odd crowd barrier, stop signs at road ends, a speed sign along the way.
- Both do nothing until `Assets.Yard` exists.

## Rebuilding
1. `blender -b --factory-startup --python assets/blender/scripts/build_yard.py -- .` writes
   `assets/export/Yard_Kit.fbx` (and `assets/export/yard_json/` for judging in Studio first).
2. Upload the FBX as a Model (Open Cloud; current upload: asset 75598322867672), insert it as
   `workspace.YardKit`, run
   `scripts/studio/import_yard.luau`, and save the selected `Yard` folder as `assets/roblox/Yard.rbxm`.
