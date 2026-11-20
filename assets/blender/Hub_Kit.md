# Hub kit

The Undercroft and Haven (`assets/blender/scripts/build_hub.py`), in `ReplicatedStorage.Assets.Hub`
(`assets/roblox/Hub.rbxm`, upload asset 102365745142389, imported with
`scripts/studio/import_hub.luau`). Nothing in the kit collides.
- **The Undercroft:** HubService's greybox stays as the colliders (hidden), and pure dressing the kit replaces is removed. The kit is placed by `HubService.dress`.
- **Haven:** the compound's greybox walls stay as colliders. `Sites.havenDress` adds the gate posts, lamp posts and hatch shed colliders.

| Piece | Where | What | Triangles |
|---|---|---|---|
| Hall | the whole station (180 x 56 x 26) | tiled barrel vault on ribs, columns with tiled skirts and the oxblood livery band, tiled walls, enamel name boards (HAVEN CROSS, set in code), tiled platforms with the edge tiles and safety line, ballast, sleepers and rails, cable runs, grime | ~4k |
| Barricade | west tunnel mouth | scrap sheets, timber braces, sandbags, razor wire, a NO WAY THROUGH board | ~1k |
| Stairwell | east stairs | tiled risers and treads with nosings, handrails, a tiled side wall, a parapet on the platform side, a painted arrow | ~0.5k |
| TrainCar | the dead train | body with windows (some glass gone), doors slid open at the greybox's gaps, curved roof, bogies; curtains, mattresses, a stove, crates inside | ~1.2k |
| StallSupplies, StallGuns, StallFence, StallRepairs | the four stalls | planks and corrugated tin over the greybox stall, counters with tin tops, shelves; filters, medkits and ammo / a gun rack / junk, scales and a ledger / radios, a generator and wire | ~1.7k each |
| StashLocker, Wardrobe, Workbench | south platform (and Haven) | lockers, a wardrobe with a cracked mirror and a coat, a scarred bench with a vice, a press and a tool board | small |
| FireDrum | the three fires | oil drums with grates and embers (HubService keeps the flame and the light) | small |
| WardenDesk, MedicCorner, Kitchen, DrawingBoard, Laundry, Bedroll, TarpTent | round the platforms | the warden's desk and map board, the medic's cots, bottles and still, a cooking stand, the children's drawings, washing on lines, bedrolls, a tarp tent | small |
| ScrapWall, HavenGate, HatchHouse, LampPost | Haven | scrap-and-timber walls on a sandbag foot with barbed wire, a timber gate in each gap with a lamp and a HAVEN board, a tin shed over the hatch with a lamp and an UNDERCROFT board, warm lamp posts | ~2k / small |

## Not yet
- Haven has no locals standing about (NPCs are gameplay, not set dressing).
- The stash locker and bench at Haven sit over greybox stations of slightly different sizes.
