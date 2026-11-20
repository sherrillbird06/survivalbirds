# Landmark kit

The landmarks' modelled skins (`assets/blender/scripts/build_landmarks.py`), in
`ReplicatedStorage.Assets.Landmarks` (`assets/roblox/Landmarks.rbxm`, upload asset 91852855812591,
imported with `scripts/studio/import_landmarks.luau`). Each piece is built to the size of the greybox
part it dresses. That part stays as the invisible collider, so gameplay keeps every surface it had.
Nothing in the kit collides. `Kit.landmark` places a piece and returns nil when the kit isn't in the
place; the greybox then shows as before.

| Piece | Where | What | Triangles |
|---|---|---|---|
| DamBay | Regions.reservoir, 40-stud bays along the dam (not the spillway's gate section) | buttress pier, lift lines, joints, a gallery door, stained upstream face, parapets, railings, lamp posts | ~0.5k |
| Spillway | under the spillway water | 18 concrete steps, 43 down over 70, side walls, an apron | ~0.5k |
| StandSection / StandRuin | Landmarks.stadium, 32 sections (every seventh a ruin) | 14 tiers of seats with some gone, a tunnel mouth, front wall and rail, raking columns, back wall; the ruin's middle is fallen to a rubble heap | ~10k / ~11k |
| FloodMast | the stadium's four floodlights | 120-stud braced lattice, a dead lamp bank turned to the pitch | ~1.5k |
| FallenSkin | Landmarks.collapsedTower | curtain walls (grimy, broken or gone onto a dark core), floor ribs, plant-room louvres, slab ends and rebar at the break | ~7k |
| StumpSkin | the tower's stump | curtain walls with the top broken off ragged | ~2k |
| FuelTank | Fuel Depot, six tanks | welded courses with rust, coned roof, a stair wound round it, pipes and valves | ~2k |
| Watchtower | Militia Post, Rust's Yard, Raider Den | four braced timber legs, a sandbagged deck, a tin roof, a ladder | ~1.4k |

Colliders the greybox didn't have: the stands' ramps along the seat nosings (foot, back wall, and a
low rubble block in a ruin's gap), and the watchtower's legs, deck, parapets and a TrussPart ladder.
The fallen tower and the stump get a dark core part behind the glass (and an underside for the
tower). The stump's collider is cut to 40 studs so nobody stands on its old roof.

## Not yet
- The stands' stairs are visual only (the collider is a ramp along the nosings).
- The fuel tanks' stairs aren't climbable.
