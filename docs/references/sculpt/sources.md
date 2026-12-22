# Sculpt pipeline references (job P1)

View-only study frames. Don't ship them or trace them.

| Files | Source |
|---|---|
| `abbott_*.jpg` | Jen Abbott Creates, "How to bake normal maps with a cage in Blender [2.93]", https://www.youtube.com/watch?v=37z6bZzZbms (300 s, captions read in full) |
| `masterj_*.jpg` | Masterj2001, "Blender Normal Baking Tutorial, Helmet Tutorial, Episode 3" (listed as "Normal Baking in Blender 4.5"), https://www.youtube.com/watch?v=mXfh-nwJP9A (2558 s, captions read 3:12-26:19) |
| `kasyanik_*.jpg` | Anastasia Kasyanik, "Sculpting and Texturing a Stylized Wooden Room", 80.lv, 2021-01-18, https://80.lv/articles/sculpting-and-texturing-a-stylized-wooden-room/ |

File names carry the time in the video (mmss).

## What each one gave us

**Abbott, cage bake of a plank.** Her test piece is ours: a plain box and a dense plank with chipped
ends. She grows a copy of the low mesh until no part of the dense one pokes through (1:12), sets the
image to Non-Color, picks dense then low, and bakes NORMAL with that cage (3:10).
*Rule:* the cage must clear the highest point of the sculpt.
*In the build:* `measure_cage` measures how far the sculpt stands proud and how deep it cuts, and sets
`cage_extrusion` and `max_ray_distance` from that instead of a guess.

**Masterj2001, high to low in Blender 4.5.** Weighted normals on Face Area with Keep Sharp (8:20), then
triangulate with Keep Normals so every engine agrees on the surface. Extrusion 0.05 and ray distance
0.1, "double the extrusion" (12:25). Stray green or cyan lines mean rays hit the wrong surface (13:32).
A small bevel on a 90 degree edge stops the dark bleed (19:45). Turning the noise threshold off cleans
up a speckled bake (25:45).
*Rule:* no bare 90 degree edge on a low mesh that gets a baked normal map.
*In the build:* `finish_low` (bevel, weighted normals, triangulate) and `bake_set` (adaptive sampling
off). The ray distance also has to reach the deepest cut, so ours is the larger of the two numbers.

**Kasyanik, planks in order.** Straight divisions first, then grain with uneven width, knots as bent
spirals, slashes, flattened chamfers, and last a carved end grain on every cut end.
*Rule:* every visible plank end shows end grain.
*In the build:* `plank_relief` follows her order. Her proportions are stylised; ours stay at scan scale.
