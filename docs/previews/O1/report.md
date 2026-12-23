# O1 Suburbs (2026-12-23, evening)

Approved by the owner on 2026-12-23: the test piece (water tower, one lane of houses, the garage gate), the new sky,
and sculpted ground across the whole zone. No other buildings in the zone are built, and neither is the boss.

## New since the second try
- **Sky:** broken clouds over muted blue instead of the flat grey. sky_new.jpg.
- **Ground:** the whole zone, 2,400 x 2,080 studs, is one sculpted surface in 3,020 tiles. It has rutted lanes, a
  crossing road with broken edges, the spur's stone bed, a stream that wanders down the ravine, a pond behind an earth
  dam, ploughed fields gone to straw, 77 old vegetable plots, leaf litter under the tree lines, and worn yards at the
  farm, gas point, chapel, dump and bus loop. ground_new.jpg.
- **Tower:** it can be climbed inside to the top, and a far copy keeps it in view across the zone.

- **Meadows:** weeds, tall grass and nettles across the whole zone, saplings beside the old trees and willow by the water.
  Each player's machine grows them round the camera, the same for everyone; nothing grows on roads, rails or in the water.
  compare_meadow.jpg.

## References and the one thing taken from each
Side by side in compare_1.jpg, compare_2.jpg and compare_ground.jpg; credits in docs/references/zones/suburbs/sources.md.
- dacha_beds: long raised strips of dug soil behind the house
- dacha_plots_overgrown: weeds take the strips unevenly
- dacha_lane_track: pale track with grass verges
- gas_point_field: field in broken straw patches, road edge broken onto gravel
- tower_brick_timber_head, izba_grey_long, izba_room_wide, gas_yalutorovsk, coop_alley_tula_summer, coop_mouth_dusk,
  dacha_autumn_birch: as in the second try

## Checks
| Rule | Result | Evidence |
|---|---|---|
| Fog removed, approved lighting | PASS | 89f4658. One change: clear dawn's air is thinner and warmer, because the old haze hid the new sky |
| No flat grey sky | PASS | sky_new.jpg; the six pictures aren't uploaded yet, so the game still shows the old ones |
| Ground sculpted, not terrain or a painted plane | PASS | ground_*.jpg; seen at the lane, gate, garages, field, stream, pond, road and beds, not at every spot |
| Tiles meet with no crack | PASS | all 25 squares agreed on their shared edges; none seen in captures |
| Each mesh fits Roblox's limit | PASS | spec, largest 14,812 of 20,000 |
| Open houses and tower can be entered | PASS | search with a character-sized box on the final ground: 8 of 8 houses, both ways, and the tower top |
| Open garages can be entered | PASS EARLIER | 8 of 8 by the lane, before the ground was recut; not rerun |
| Every house is reached through its own gate | PASS | 11 of 11, searched the same way; two gates had missed their paths |
| Every garage has paving at its door | PASS | spec; one row had it on the wrong side |
| Pond holds its water, stream has a bed | PASS | specs; water measured at -3.52 and -13.56 studs |
| Meadow plants cost per frame | MEASURED IN STUDIO | about 2 ms for swaps, 1.5 to 6 ms while growing, a rare frame over 10 ms; not a game frame rate |
| Plants stand on the ground, none in the water | PASS | spec, and none off its ground in a run of the client code, also when the ground loads late |
| Fence panels stop at the gates | PASS | spec; two gates had panels almost 2 studs in |
| Brick bar | NOT MEASURED | |
| Something moves in every view | FAIL | nothing moves yet |
| 60 fps on a mid-range PC | NOT PROVEN | needs the import |
| Walked in a playtest | NOT DONE | un-imported models vanish in a playtest |
| check.sh | PASS | "All checks passed" |
| Specs | all pass but 1 | RoadCondition "wet twin": the test place has no game materials |

## Worse than the references
- Past about 40 studs the meadows still read thin: low grass is only drawn close by.
- Open horizons show a band of flat colour above the ground (brown-orange at golden hour).
- The garage alley has fewer weeds along the doors than the photo, and log surfaces are soft at 5 studs.
- The culvert under the railway is still a closed bank.

## Import
1. Sky: upload the six pictures in assets/textures/sky as images and send me the six ids, each with its file name.
2. Buildings: Studio, File, Import 3D: the 17 .fbx files in assets/export/Suburbs_Kit, 1 unit to 1 stud. Then upload each
   one's three pictures (_Color, _Normal, _Roughness; 51 in all).
3. Ground: the same way, the 16 .fbx files in assets/export/Suburbs_Ground. No pictures: they wear the twelve approved
   grounds. Keep the part names; they say where each tile goes.
4. Tell me when they are in. I place them, walk it in a playtest and measure the frame rate.

## Skills
Used: writing-plans (plan), level-design (sight lines, ways in), roblox-building (light, collision), watch-video (references).
roblox-reviewer ran after the yes, before the commit: seven findings, all fixed; and again on the meadow code: five medium findings, all fixed, and most of the small ones.
