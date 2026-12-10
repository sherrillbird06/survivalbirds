# Baseline before the environment overhaul (2026-12-09)

What players have now (release 28, game version 0.19.0), measured with the milestone-0 tools so
every later milestone compares against it. Plan: `docs/superpowers/plans/2026-12-09-roads-m0-m1.md`,
Task 4; design: `docs/superpowers/specs/2026-12-09-environment-overhaul-design.md` §2 and §7.

## How it was taken

- **Places:** the release-28 bakes `build/release28_<Area>.rbxl`, with only `Config/Coverage`,
  `Util/Coverage` and `Config/CaptureSpots` injected (no other code changed).
- **Coverage:** `scripts/studio/audit_coverage.luau` in Edit. 256-stud cells sampled at 8 × 8
  subcell centres against part footprints; water from terrain rays. Scores count only playable
  cells (200 studs in from the area's edge, outside site keep-outs).
- **Captures:** `scripts/studio/capture_server.luau` / `capture_client.luau` in Play at 13:00, clear
  weather; saved with `scripts/capture_window.ps1` (crop `16,336,285,119`, 1641 × 695, stored at 1280 wide). Frame times
  are the mean `RenderCPUFrameTime` / `RenderGPUFrameTime` over 3 s, read with Studio in front.
- **Machine state:** the laptop was on battery (about 24%), so frame times carry power-saving
  noise; the milestone check repeats them on the same machine, plugged in, and compares means.

Legend: `.` nothing, `,` under 5% cover, `:` 5–15%, `+` 15–35%, `#` 35% and up, `~` water. Rows run
north to south, columns west to east.

## North (`release28_North.rbxl`)

area North: 56 x 24 cells of 256, 114284 parts marked 22998 subcells.

| Scope | Empty | Empty or sparse | Cells |
|---|---|---|---|
| area | 0.29 | 0.43 | 1140 |
| Financial | 0.06 | 0.22 | 356 |
| RailYard | 0.80 | 0.90 | 328 |
| Reservoir | 0.32 | 0.88 | 134 |
| Ridge | 0.00 | 0.00 | 322 |

```
################,,,,,,,,~~~~~~~~,,.,..,,........,.......
################:,,,:.,,~~~~~~~~..,,..,,................
################,,,.,.,,~~~~~~~~,:,,,.,,................
################:.,..,,.~~~~~~~~..:.,,,,.,,,,..,,:,...,.
################,...,,,.~~~~~~~~...,:,,.:+:::+:::::+::::
################,,,.,,.++++~~+++:,,,.,,,......,.........
################.,,,,,,,,.,,,,:.....:,,,................
###########+####,.,,,,.,...,.,,.,,...,,,................
################,:,....:,..,..,....,.,..................
################,#+:+::++:+.,+::++++::+,................
#####+:#########.::,:::+::+,:+::+:::::#,,..,........,,..
#####.:+########,+::::,+::#:,+:::::+,,+,.,,...,...,.,,,.
#####:,#########:+++++++::+,,+::+::++#+,::::::::+:::::+:
################.+:,:::#:,:,,::::::::++,.......,........
################:+:++:,+:::.,+##::,+:::.................
################,++#+::+#++,:+:++:,+::#+................
################.+:::+++::+::+:::::+:,+,..,.............
+#######+###+###,:,:+:+:::+:+#+:+:,,::+.................
##########+#####:+:+++#+:+#:,++++::+::#......,,.......,,
################+#+:+::+:##,,:#:+::+::+,.,,....,....,,..
################,:#+++,++#:,:+::::,+:::,...,............
################,+:#+::##:+,,++++::++:+,.......,........
################,+:+:::+:::,,+::::+:::+,.+,:,..........,
################++::+:,::::,.:::+:,+:::.................
```

| # | Spot | CPU ms | GPU ms | Capture |
|---|---|---|---|---|
| 01 | Ridge | 9.79 | 9.89 | `North-01-Ridge.jpg` |
| 02 | Reservoir | 9.51 | 9.75 | `North-02-Reservoir.jpg` |
| 03 | Financial | 12.38 | 11.40 | `North-03-Financial.jpg` |
| 04 | RailYard | 14.40 | 11.06 | `North-04-RailYard.jpg` |
| 05 | FinancialPlaza | 10.70 | 10.45 | `North-05-FinancialPlaza.jpg` |
| 06 | EmptyReservoirMeadow | 10.64 | 10.66 | `North-06-EmptyReservoirMeadow.jpg` |
| 07 | EmptyRailYardLot | 15.42 | 13.92 | `North-07-EmptyRailYardLot.jpg` |
| 08 | EmptyRidgeForest | 24.25 | 17.60 | `North-08-EmptyRidgeForest.jpg` |
| 09 | RoadAlong | 11.68 | 11.20 | `North-09-RoadAlong.jpg` |
| 10 | BuildingFront | 11.92 | 10.68 | `North-10-BuildingFront.jpg` |
| 11 | Junction | 12.09 | 12.01 | `North-11-Junction.jpg` |
| 12 | BorderFinancialRail | 9.80 | 10.34 | `North-12-BorderFinancialRail.jpg` |
| | **Mean** | **12.72** | **11.58** | |
| | Limit (+20%) | 15.26 | 13.90 | |

## Suburbs (`release28_Suburbs.rbxl`)

area Suburbs: 16 x 32 cells of 256, 217435 parts marked 4894 subcells.

| Scope | Empty | Empty or sparse | Cells |
|---|---|---|---|
| area | 0.00 | 0.05 | 420 |
| Suburbs | 0.00 | 0.05 | 420 |

```
,:::::+::::+:+::
.:::::::::::::::
,+++++++++++:++:
,++++++++:+++++:
.:+,:::::::::,::
,++++++++:++:++:
,++:+++++++++++:
,:::,:::::::::,:
,++++++++:+++++:
,++:+++++++++++:
.:::,:::::::::,:
,+++++++++++:++:
:+++++:++++++++:
.:::::,::,::::::
,++++++++++++++:
,++:+++++++++++:
.::,,:,::::,:,::
:++++++++++++++:
,++++++++:+++++:
.:::::,::::::,,:
,++:+++++++++++:
,++++++++++++++:
,:::::::,,:::::,
,+++++++++++++++
,++:+++++++++++:
.:::::,:+,::,::,
:+++++++++++++++
,++++++++++++++:
.::::::,::::::::
,++++++++++++++:
,++::::++::+::::
,..,.,..........
```

| # | Spot | CPU ms | GPU ms | Capture |
|---|---|---|---|---|
| 01 | Suburbs | 13.74 | 12.51 | `Suburbs-01-Suburbs.jpg` |
| 02 | EmptyBlockA | 23.49 | 16.77 | `Suburbs-02-EmptyBlockA.jpg` |
| 03 | EmptyBlockB | 16.42 | 12.80 | `Suburbs-03-EmptyBlockB.jpg` |
| 04 | EmptyBlockC | 16.09 | 12.74 | `Suburbs-04-EmptyBlockC.jpg` |
| 05 | RoadAlong | 22.60 | 17.51 | `Suburbs-05-RoadAlong.jpg` |
| 06 | HouseFront | 15.08 | 11.10 | `Suburbs-06-HouseFront.jpg` |
| 07 | Junction | 25.67 | 19.41 | `Suburbs-07-Junction.jpg` |
| 08 | BorderEast | 17.32 | 12.35 | `Suburbs-08-BorderEast.jpg` |
| 09 | BackFences | 23.79 | 19.63 | `Suburbs-09-BackFences.jpg` |
| 10 | CrossStreet | 21.94 | 17.19 | `Suburbs-10-CrossStreet.jpg` |
| 11 | NorthEdge | 12.86 | 12.01 | `Suburbs-11-NorthEdge.jpg` |
| 12 | Driveways | 22.80 | 17.72 | `Suburbs-12-Driveways.jpg` |
| | **Mean** | **19.32** | **15.15** | |
| | Limit (+20%) | 23.18 | 18.17 | |

## SouthEast (`release28_SouthEast.rbxl`)

area SouthEast: 40 x 32 cells of 256, 141518 parts marked 17512 subcells.

| Scope | Empty | Empty or sparse | Cells |
|---|---|---|---|
| area | 0.03 | 0.10 | 1018 |
| Contested | 0.00 | 0.00 | 238 |
| Downtown | 0.04 | 0.12 | 298 |
| Hospital | 0.00 | 0.03 | 223 |
| Industrial | 0.12 | 0.19 | 185 |
| Port | 0.01 | 0.30 | 74 |

```
:+:+++:+:++::+++++:+:++..,.....,........
+#+#####+##++##+++##+##:::+:+:+++++++++.
++++~+#+###+++##++#+##+..::+:::::++++::.
+#+:#++###+::++#+++++++..++#:+++++++:++.
+#+###+#+##++##+###+++#..+::::::+:++:::.
+#++##+####::##+#+##+:+,.++:::++::#++++.
:#+########,,+####+###+,.#+++::+#:+++++.
:#####++++#+~~###+#++##..#+:+++:+::+:::.
+++#+++##+#:~#+##+#+##+.,#+#+++++++++++.
:+####+++##+,#++++++++#..:+:+++:++:::::.
+#+##+++++#+:#+++##+###..#+++:+:+:++:~~~
:++#####+#+:,+++##+++##.,:+++:++:++:,~~~
:####++#+++::####+++++#.,+:++++:+::+.~~~
+#+++###+##+~+#++++++++..+,,,,,,,,:.~~~~
+#~##++####:~~~~~~~~~~~~~~~~~~~~~~~~~~~~
,:,:,,,,,,,,,,,,,.,,,,,,,.........,..~~~
::+,::::::::,:,,:+++:++:+++:+++:,,,,:~~~
:+#+++:+:++++++::###+++++#++++++::::+~~~
:+:++++##++###+:++++++++#+++++#+.::,:~~~
+++:++++:+::+:++:+###++++++:+++:,:::+~~~
:++++++++++#+++::++++++##+:#++++,:::+~~~
+##+++##+++++++::++++++#++++++#:,,:,:~~~
:+#++#+:,#++:+#:++++++++++#+#+++,::,+~~~
:+#+++:++++++++++++##+++####++++++::+~~~
,:+:+++,,+:+++:+:++++++##++#+++:,,,,:~~~
:##++#+#+#+##+++:++#++####+++++:::,:+~~~
,++:++++++:++:::+++#+++#+###+#++::::+~~~
:+++:++:+#+++++++++++#+#++:+++++::,,:~~~
:+#++++++###+++::++++++++++#++++,:::+~~~
:++++#+++#+++++++++++#+++#++++#+:+:::~~~
:+++++++:++:+++++++++##++++#+++::,:,:~~~
,+++++++++:++++:,:++::+::::::+::::,::~~~
```

| # | Spot | CPU ms | GPU ms | Capture |
|---|---|---|---|---|
| 01 | Downtown | 10.61 | 8.80 | `SouthEast-01-Downtown.jpg` |
| 02 | Industrial | 9.88 | 8.85 | `SouthEast-02-Industrial.jpg` |
| 03 | Hospital | 14.72 | 13.60 | `SouthEast-03-Hospital.jpg` |
| 04 | Contested | 8.59 | 10.81 | `SouthEast-04-Contested.jpg` |
| 05 | Port | 10.60 | 11.47 | `SouthEast-05-Port.jpg` |
| 06 | EmptyBorderCorridor | 11.46 | 12.48 | `SouthEast-06-EmptyBorderCorridor.jpg` |
| 07 | EmptyIndustrialEdge | 9.80 | 8.82 | `SouthEast-07-EmptyIndustrialEdge.jpg` |
| 08 | EmptyIndustrialLot | 8.59 | 8.90 | `SouthEast-08-EmptyIndustrialLot.jpg` |
| 09 | RoadAlong | 8.58 | 9.76 | `SouthEast-09-RoadAlong.jpg` |
| 10 | BuildingFront | 8.72 | 10.03 | `SouthEast-10-BuildingFront.jpg` |
| 11 | Junction | 8.07 | 9.05 | `SouthEast-11-Junction.jpg` |
| 12 | BorderRiverBank | 7.21 | 7.09 | `SouthEast-12-BorderRiverBank.jpg` |
| | **Mean** | **9.74** | **9.97** | |
| | Limit (+20%) | 11.68 | 11.97 | |

## Notes

- **Instances:** the North's `workspace.Map` holds 288,916 descendants (cap 420k). The other two
  areas are counted at the milestone check against the same cap.
- **The Ridge** reads full: its Fill trees' crowns cover the ground, though the 2026-12-09 ray
  audit saw through them (they can't be queried). Without the Ridge the North is 40% empty.
- **Suburbs** reads denser than the ray audit for the same reason (grass, fences and clutter
  count); its emptiness is the repetition the captures show, not bare ground.
- The release-28 Suburbs still has falling leaves round the camera; they're gone on this branch.
