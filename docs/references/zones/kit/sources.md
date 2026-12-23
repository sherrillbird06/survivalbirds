# Zone kit (O0): references and what was taken from each

## Pages
| Page | What we took |
|---|---|
| [Expanded Terrain full launch](https://devforum.roblox.com/t/full-launch-publish-games-with-custom-terrain-materials-and-performance-improvements/4950620) | Up to 62 materials; terrain stays at least 16 voxels (64 studs) thick, because thinner ground can vanish on clients and saves nothing. |
| [Custom terrain materials](https://create.roblox.com/docs/parts/custom-terrain-materials) | Slots 2-22 are the engine's own, 23-63 are free: the palette takes 23-46. The Expanded Terrain switch can't be set by a script. |
| [Duvall Drive: Materialize the world](https://create.roblox.com/docs/resources/the-mystery-of-duvall-drive/materialize-the-world) | About ten ground materials, each with a shallow-puddled version: dry under roofs, wet in the open. |
| [GrassLength full release](https://devforum.roblox.com/t/full-release-enabling-grasslength/3064300) | One blade length for the whole place, not scriptable, and off under memory pressure: tall weeds are meshes. |
| [1k-4k triangles per tree](https://devforum.roblox.com/t/is-1k-4k-tris-per-tree-model-decent-for-performance/4022269) | Overdraw costs more than triangles: leaf meshes are cut close to the leaf, and the far tree drops cards. |
| [Kyiv Independent, Kakhovka reservoir](https://kyivindependent.com/deer-and-boar-could-roam-forests-in-the-kakhovka-reservoir-in-five-years) | Willow and poplar 3-5 m tall after one year, 20 plants a square metre, on wet silt only; crushed shells underfoot. |
| [RFE/RL, Kakhovka two years on](https://www.rferl.org/a/ukraine-kakhovka-dam-reservoir-nature-ecology-water/33435091.html) | A thicket over head height that you lose your way in: dense clumps, not single trees. |

The two articles' photos are press photos and this repo is public, so they are linked, not saved. The
Kyiv Independent's third photo is the one to look at: bare stones, then low weeds, then a wall of willow.

## Photos (Wikimedia Commons)
| File | Source | Licence | What we took |
|---|---|---|---|
| halt_63km_high_platform.jpg | [63 км Волх. напр.](https://commons.wikimedia.org/wiki/File:63_%D0%BA%D0%BC_%D0%92%D0%BE%D0%BB%D1%85._%D0%BD%D0%B0%D0%BF%D1%80..jpg), genar | CC BY-SA 3.0 | High platform: a slab deck overhanging its piers, dark underneath, a railing along the back, steps at the end. |
| halt_11km_platforms.jpg | [Платформа 11 км](https://commons.wikimedia.org/wiki/File:%D0%9F%D0%BB%D0%B0%D1%82%D1%84%D0%BE%D1%80%D0%BC%D0%B0_11_%D0%BA%D0%BC_(%D0%97%D0%B0%D0%BD%D0%B5%D0%B2%D1%81%D0%BA%D0%B8%D0%B9_%D0%9F%D0%BE%D1%81%D1%82_%E2%80%94_%D0%93%D0%BE%D1%80%D1%8B).jpg), Красный | CC BY-SA 4.0 | Bare brown ballast between the rails, growth only outside it. |
| halt_133km_low_plank.jpg | [О.п. 133 км](https://commons.wikimedia.org/wiki/File:%D0%9E.%D0%BF._133_%D0%BA%D0%BC,_%D0%92%D0%B8%D1%82%D0%B5%D0%B1%D1%81%D0%BA%D0%BE%D0%B5_%D0%BD%D0%B0%D0%BF%D1%80%D0%B0%D0%B2%D0%BB%D0%B5%D0%BD%D0%B8%D0%B5,_%D0%92%D0%B5%D0%BB%D0%B8%D0%BA%D0%BE%D0%B5_%D0%A1%D0%B5%D0%BB%D0%BE.jpg), Neu-Zwei | CC BY-SA 4.0 | Tall weeds pressed right up to the hut, bench and post; nothing where people step off. The ticket office's size, pale silicate brick, low gable and black letters painted straight on the brick. |
| halt_117km_board.jpg | [Платформа 117-й км](https://commons.wikimedia.org/wiki/File:%D0%9F%D0%BB%D0%B0%D1%82%D1%84%D0%BE%D1%80%D0%BC%D0%B0_117-%D0%B9_%D0%BA%D0%BC_(%D0%9B%D1%83%D0%B6%D1%81%D0%BA%D0%B8%D0%B9_%D1%80%D0%B0%D0%B9%D0%BE%D0%BD)._%D0%A2%D0%B0%D0%B1%D0%BB%D0%B8%D1%87%D0%BA%D0%B0_%D0%BD%D0%B0_%D0%BF%D0%BB%D0%B0%D1%82%D1%84%D0%BE%D1%80%D0%BC%D0%B5_01.jpg), Paul Kaganer | CC BY-SA 4.0 | Name board over a wide timetable, both on two square steel posts, about a man's height. |
| halt_5km_overgrown_track.jpg | [5 км Выборг - Вещево](https://commons.wikimedia.org/wiki/File:5_%D0%BA%D0%BC_%D0%92%D1%8B%D0%B1%D0%BE%D1%80%D0%B3_-_%D0%92%D0%B5%D1%89%D0%B5%D0%B2%D0%BE.JPG), Никич | CC BY-SA 3.0 | Track gone quiet: rust-orange rails, split sleepers, low weeds beside the rail and young birch at the edge. |
| bus_stop_varenka.jpg | [Недіюча автобусна](https://commons.wikimedia.org/wiki/File:%D0%9D%D0%B5%D0%B4%D1%96%D1%8E%D1%87%D0%B0_%D0%B0%D0%B2%D1%82%D0%BE%D0%B1%D1%83%D1%81%D0%BD%D0%B0.jpg), Kobelskiy Dmytro | CC BY-SA 4.0 | Shelter shape: three walls, a flat slab roof jutting out over the front, a bench along the back, paint gone at the foot. |
| bus_stop_sevsk.jpg | [Bus stop in Sevsk](https://commons.wikimedia.org/wiki/File:Bus_stop_in_Sevsk.JPG), Андрей Романенко | CC BY-SA 3.0 | Plain painted box with a thick roof slab: the second shelter shape. |
| bus_stop_tokarivka.jpg | [Токарівка, зупинка](https://commons.wikimedia.org/wiki/File:%D0%A2%D0%BE%D0%BA%D0%B0%D1%80%D1%96%D0%B2%D0%BA%D0%B0,_%D0%B7%D1%83%D0%BF%D0%B8%D0%BD%D0%BA%D0%B0.JPG), Ievsiukova & Soloviova | CC BY-SA 4.0 | Tiled front with leaning side walls: the third shelter shape. The pattern is our own. |
| crossing_rostokino.jpg | [Rostokino, wooden level crossing](https://commons.wikimedia.org/wiki/File:Moscow,_Rostokino_freight_station,_wooden_level_crossing_(21059393390).jpg), Gennady Grachev | CC BY 2.0 | Dark planks laid along the rails, between and outside them, with whitened ends. |
| window_kryazhevoye.jpg | [Kryazhevoye store](https://commons.wikimedia.org/wiki/File:Kryazhevoye_Store.jpg), Tadusj | CC BY-SA 4.0 | A barred window deep in a brick wall: painted timber frame, broken panes; wavy slate sheets on the roof. |
| kassa_metallostroy.jpg | [Металлострой, касса](https://commons.wikimedia.org/wiki/File:%D0%9C%D0%B5%D1%82%D0%B0%D0%BB%D0%BB%D0%BE%D1%81%D1%82%D1%80%D0%BE%D0%B9._%D0%9A%D0%B0%D1%81%D1%81%D0%B0.JPG), Dmitry Fomin | CC BY 3.0 | The ticket hatch low in the window, over a ledge for money. |

Searched "abandoned railway platform elektrichka" and "Soviet bus stop" on Wikimedia Commons.
