# Signs to bake in Blender (later job)

These are fixed words still drawn by a SurfaceGui in PT Sans Bold. Each becomes a texture on its
model (OFL Cyrillic font or painted strokes, with wear), and its `boardText`/`label` call goes.

| Words | Where it's built |
|---|---|
| DANGER / KEEP OFF THE TRACK | HubService, Undercroft east wall |
| HAVEN CROSS (station name boards, 8) | HubService |
| NO WAY THROUGH | HubService, west barricade |
| STAIRS UP TO HAVEN | HubService, stairwell plate |
| SHUT · TAKE THE TRAIN | HubService, Haven hatch shed |
| Trader stall signs (one per stall) | HubService, greybox stall |
| ВЫХОД · EXIT and the other bunker signs | BunkerService `label` calls |
| CONTESTED ZONE · NO SAFE PASSAGE BEYOND THIS POINT | MapService/Landmarks, gantry |
| Metro tunnel boards | MapService/Landmarks `boardText` |
| HAVEN (gate board) | MapService/Sites |
| Chalk X on a searched container (10-20 painted decals) | LootService `mark` |

Stays SurfaceGui (words come from data): the departures board (HubService `departuresBoard`).
