# Metro kit

The metro's tunnels, station halls and street entrances (`assets/blender/scripts/build_metro.py`), in
`ReplicatedStorage.Assets.Metro` (`assets/roblox/Metro.rbxm`, upload asset 70752429806831). Nothing
in the kit collides. `Landmarks.metro` builds the greybox and keeps it as the colliders (hidden), then
dresses it with `dressTunnel` and `dressStation`.

| Piece | Where | What | Triangles |
|---|---|---|---|
| TunnelBay | every 80 studs of every line | a ribbed lining with a rounded crown, seepage streaks, cable runs on brackets, a raised walkway with a safety line and a rail, ballast, sleepers, rails, a drain | ~2.5k |
| ServiceDoor | every 240 studs, alternating walls | a recessed steel door, a cabinet, a hose reel, a phone box, an emergency lamp; only every other lamp is lit, so long stretches stay dark | ~0.2k |
| Collapse | once on each line over 3000 long | the lining down across two thirds of the tunnel on a rubble heap: squeeze past on the walkway side | ~1.8k |
| (Hub's TrainCar) | one or two per line | an abandoned car on one side of the bed, cover (tagged) | ~1.2k |
| HallWall, HallWallOpen | each station side | tiles, a navy livery band, plaster, enamel name boards (the station's name, set in code); the open one has a framed tunnel mouth | small |
| HallFloor, HallCeiling | each station | worn tiles and litter; a coffered ceiling with dead light boxes, open over the stair shaft | ~0.5k / ~4.3k |
| Column, Bench, TicketBooth, Turnstiles | each station | four columns, benches by the walls, a booth and a line of turnstiles by the stairs | small |
| Lair | Central, Uptown, Eastside, Medical (the stations with creature spawns) | a mound of debris and cloth with bones round it | ~1.4k |
| MetroEntrance | over each station's shaft on the street | posts, a glazed roof (some panes gone), railings round the drop, a METRO board with the station's name | ~0.5k |

## Not yet
- The station stairs are the greybox ramps.
- The service alcoves are dressing on the wall, not rooms you can walk into.
