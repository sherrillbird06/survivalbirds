# Hub kit

The Undercroft and Haven (`assets/blender/scripts/build_hub.py`), in `ReplicatedStorage.Assets.Hub`
(`assets/roblox/Hub.rbxm`, upload asset 102365745142389 revision 2, imported with
`scripts/studio/import_hub.luau`: brick, stone and concrete use the benchmark street's PBR sets, glass its atlas). Nothing in the kit collides.
- **The Undercroft:** HubService's greybox stays as the colliders (hidden), and pure dressing the kit replaces is removed. The kit is placed by `HubService.dress`.
- **Haven:** the compound's greybox walls stay as colliders. `Sites.havenDress` adds the gate posts, lamp posts and hatch shed colliders.

| Piece | Where | What | Triangles |
|---|---|---|---|
| Hall | the whole station (180 x 56 x 26) | flat concrete ceiling on deep cross-beams with ribs between, ochre-clad columns on dark plinths, cream tile over a dark dado, enamel name boards (HAVEN CROSS, set in code), tiled platforms with a wide yellow tactile edge, ballast, sleepers and rails, cable runs, grime, end walls round the tunnel portals | ~7.3k |
| Tunnel | both ends (the east one turned) | the tiled lining with a dark lower band and ribs, vents, cables on brackets, dead bulkhead lamps, the track | ~2.8k each |
| Collapse | the east tunnel's far end | earth, fallen lining slabs, rubble and broken props (HubLayout's EastCollapse wall stops players at its foot) | ~0.8k |
| BrickFront | the north wall over the market | the old surface station's brick front: arched bays over the stalls, round-headed windows (lit, dark or boarded), pilasters, a corbelled cornice | ~4.7k |
| CanopyBay | five along the market | a fluted cast-iron column with ornate brackets and 36 of glazed roof with a sawtooth valance | ~2.6k each |
| Pendant, Bench, Bin, ClockPost, DangerSign, FencePanel | the market's lamps; the south platform | enamel shades (HubService's bulbs hang in them), iron-and-timber benches, a bin, the blue clock post (its hands turned by StationController), a DANGER sign (words in code), the lock-up's chain-link panels | small |
| Barricade | the west tunnel's end | scrap sheets cut to the tunnel's arch, timber braces, sandbags, barbed wire, a NO WAY THROUGH board | ~1k |
| Stairwell | east stairs | tiled risers and treads with nosings, handrails, a tiled side wall, a parapet on the platform side, a painted arrow | ~0.5k |
| TrainCar | the dead train | body with windows (some glass gone), doors slid open at the greybox's gaps, curved roof, bogies; curtains, mattresses, a stove, crates inside | ~1.2k |
| StallSupplies, StallGuns, StallFence, StallRepairs | the four stalls, under the brick arches | posts and a lintel for the sign, counters with tin tops, shelves; filters, medkits and ammo / a gun rack / junk, scales and a ledger / radios, a generator and wire | ~1.7k each |
| StashLocker, Wardrobe, Workbench | south platform (and Haven) | lockers, a wardrobe with a cracked mirror and a coat, a scarred bench with a vice, a press and a tool board | small |
| FireDrum | the three fires | oil drums with grates and embers (HubService keeps the flame and the light) | small |
| WardenDesk, MedicCorner, Kitchen, DrawingBoard, Laundry, Bedroll, TarpTent | round the platforms | the warden's desk and map board, the medic's cots, bottles and still, a cooking stand, the children's drawings, washing on lines, bedrolls, a tarp tent | small |
| ScrapWall, HavenGate, HatchHouse, LampPost | Haven | scrap-and-timber walls on a sandbag foot with barbed wire, a timber gate in each gap with a lamp and a HAVEN board, a tin shed over the hatch with a lamp and an UNDERCROFT board, warm lamp posts | ~2k / small |

## Not yet
- Haven has no locals standing about (NPCs are gameplay, not set dressing).
- The stash locker and bench at Haven sit over greybox stations of slightly different sizes.
