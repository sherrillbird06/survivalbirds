# Yards kit

The Rail Yard's and the Container Port's own pieces (`assets/blender/scripts/build_yards.py`), in
`ReplicatedStorage.Assets.Yards` (`assets/roblox/Yards.rbxm`, upload asset 110731146311703). Nothing
in the kit collides: `MapService/Regions` keeps the greybox as the colliders (hidden) or adds them.
Import with `scripts/studio/import_yards.luau`.

| Piece | Where | What | Triangles |
|---|---|---|---|
| TrackBay | every 80 studs of every yard line | a ballast bed with shoulders, timber sleepers a little out of true, rails | ~370 |
| RailBoxcar | most cars on the yard lines | box wagon on two bogies: ribbed sides with rusted panels, a sliding door half open on its track, a curved roof, end ladders, couplers | ~1.3k |
| RailTanker | some cars | tank wagon on its frame, a dome with a railed grating walkway, a ladder | ~0.9k |
| RailFlatcar | some cars | flat wagon with a load of pipes chained down (its collider is cut to the load) | ~1.2k |
| SignalBox | beside each band of lines | a concrete base with a door, a timber cab glazed all round (some panes broken, one side boarded), a stair up the side, levers seen through the glass, a nameboard | ~0.5k |
| EngineShed | the yard's depot | 200 x 70 steel shed: clad walls with panels missing and a high band of glazing, two track openings at each end, a roof with skylights (some broken) and a ridge vent, two lines through it over inspection pits; walk-in | ~2.3k |
| GantryCrane | the port's crane sites | ship-to-shore crane: portal legs, a box-girder boom out over the water, the machinery house, an A-frame and stays, the trolley with its cab, the spreader on its wires, a ladder and platforms | ~1.4k |
| QuayEdge | every 40 studs of the quay's water face | a concrete coping, iron bollards, tyre fenders, a ladder down to the water | ~0.3k |
| PierBay | every 40 studs along each pier | timber decking on piles, edge beams, iron bollards | ~0.9k |

The goods shed and the port's three sheds are the district kit's Warehouse (walk-in, searchable).

## Not yet
- No station building on the yard: the lines run straight off the edge of the district.
