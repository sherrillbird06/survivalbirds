# Material library references (job P2)

View-only study images, except the CC0 scans. Don't ship or trace the others.

| Files | Source |
|---|---|
| `polyhaven_*.png` | https://polyhaven.com/a/<name>, CC0 |
| `ambientcg_Marble012.jpg` | https://ambientcg.com/a/Marble012, CC0 |
| `pablos_*.jpg` | Pablos, "Decaying Orthodox Church in a Swamp", 80.lv, https://80.lv/articles/breakdown-creating-a-3d-scene-of-a-decaying-orthodox-church-in-a-swamp |
| `lazeski_*` | Sasho Lazeski, Zoloti Vorota metro, https://gamesartist.co.uk/zoloti-vorota-metro-environment-breakdown-sasho-lazeski/ and video https://www.youtube.com/watch?v=OBXjo9tIaTo (0:28) |
| `zoloti_vorota_platform.jpg` | Wikimedia Commons, "2017-05-26 Zoloti Vorota Metro Station.jpg", CC BY-SA 4.0 |
| `zoloti_vorota_hall.jpg` | Wikimedia Commons, "P1170584-1.JPG", CC BY-SA 4.0 |

## What each one gave us

**Poly Haven pages (section 2.3).** weathered_brown_planks is 1.8 m of boards that each run the full width,
about 0.5 stud wide, with real grain and knots, but at 41% mean saturation its red paint is over AD-1.
raw_plank_wall's boards are narrower and butt-jointed. long_white_tiles shows cream glaze with brown,
uneven grout; interior_tiles shows cloudy tone changes from tile to tile.
*Rule:* take shape and grain from the scan, pull its colour down to the palette.
*In the build:* the plank strips use weathered_brown_planks. Tile grout is darker and dirtier than the
glaze, and each tile gets its own tone.

**Pablos, trim sheet.** The queue calls it a video; it is a section of the article with images. One 2048
sheet of horizontal strips of different heights, modelled in Blender and baked onto a plane, reused at
many widths. He copies the trim to its own sides so the bake carries on across the edge.
*Rule:* pad the dense sheet with copies of itself before baking.
*In the build:* every sheet wraps round, and the check measures the step across the wrap.

**Lazeski, variants.** Floor in clean, dirty and dirty/wet; walls in clean, dirty/moldy and
dirty/directional, all from one graph. No single stain may stand out, or the repeat shows.
*Rule:* one base, several states of wear.
*In the build:* the states are rows of one sheet, so they share one SurfaceAppearance and still batch.

**Zoloti Vorota, the real station.** Pillars and walls are courses of cream-white blocks, each with its own
tone from grey to yellow, joints staggered. It is warm and matte, not a white mirror.
*Rule:* tone changes block by block, not in one veined sheet.
*In the build:* each marble slab takes its own crop of Marble012 and its own warm tint.
