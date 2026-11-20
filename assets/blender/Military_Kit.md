# Military kit

The Contested Zone and Vault 7 (`assets/blender/scripts/build_military.py`), in
`ReplicatedStorage.Assets.Military` (`assets/roblox/Military.rbxm`, upload asset 74283041277127,
imported with `scripts/studio/import_military.luau`). Nothing in the kit collides. The walk-in
buildings stand on the colliders in `src/shared/Config/MilitaryLayout.luau` (generated, the
CityBuildingsLayout schema). Every other piece sits over a greybox part that stays as its collider, or
gets colliders from the code that places it.

| Piece | Where | What | Triangles |
|---|---|---|---|
| Barracks | Contested lots (`Buildings` STYLE_KIT, about a third) | prefab hut on a plinth: clad walls with battens, a tin roof, two doors, windows (some glass gone), bunks, footlockers, a stove and flue, a table and benches, arms lockers | ~1.5k |
| CommandPost | Contested lots (about a sixth) | squat concrete post: slit windows, a sandbagged roof with a radio mast, a map table, a radio desk, filing cabinets, an arms locker, a briefing board | ~2k |
| WallBay | `Landmarks.contestedWall`, every 40 studs of the wall | four precast blast-wall panels a side with footings, joints, streaks, lifting eyes, razor wire on pickets | ~1k |
| Gatehouse | the zone's three gates | two concrete sentry towers with cabs and searchlights, a gantry with a stencilled board, a guard booth, a barrier arm, a mesh gate leaf slid half across; a chicane of barriers and sandbag nests inside | ~2k |
| Helipad | both landings | jointed slab, a painted circle (worn) and H, edge lights, tie-downs, oil stains | ~0.4k |
| Hesco | the landings and Vault 7's approach | four gabion cells: mesh, liner, earth | ~0.3k |
| LightTower | the landings and Vault 7 | a floodlight trailer; a SpotLight is aimed from its lamps | ~0.3k |
| VentStack | behind Vault 7 | 72-stud banded stack with a cowl, a ladder and a red aviation lamp | ~0.9k |
| VaultShell | over Vault 7's door | thick concrete walls round the door frame, an overhanging roof slab, a spalled corner, streaks, ash, sandbags, earth banked up the sides and back | ~1.6k |
| ExitHatch | 46 behind the bunker | the vault's way out: a concrete collar and an open lid | ~0.2k |
| VaultRoom, VaultCorridor | inside | ribbed concrete, a painted band, conduit and cable trays, junction boxes, red lamp cages; the stair landing and its flight down to the corridor; the exit ladder's recess | ~1.4k |
| WeaponsLocker, SupplyLocker, AmmoCrate, MedCabinet | over the eight tagged containers | stencilled lockers and crates | small |
| Bunks, CrateStack, VaultDesk | inside | living quarters; the crate stacks are the cover between the lockers | small |

## Vault 7

- **Outside** (`BunkerService.dressOutside`, the door's frame, -Z out):
  - The door holds behind two sandbag nests.
  - **North route:** open ground between Hesco walls and a wreck.
  - **West lane:** past a container block (two high).
  - **East lane:** under a dead watchtower, which is the overwatch on the door.
  - A rusted chain-link fence rings the clearing, with a gap for each route.
  - Four floodlights are aimed at the door.
  - `Map.SITES.Vault7` (r 120) keeps city lots off the clearing.
- **Inside:**
  - The way in arrives at the top of a stair landing (8 up). The flight leads down to the corridor, then the vault: about 50 studs, a few seconds' walk.
  - The exit ladder is in a recess on the corridor's east wall. It comes up through the hatch behind the bunker, away from the door.
  - The Bunker zone covers the landing, the corridor and the vault (36 x 22 x 76).
  - The eight containers keep their tagged parts and positions.

## Not yet
- The barracks and command post have one storey; the command post's roof isn't reachable.
- The gate towers' cabs aren't enterable.
