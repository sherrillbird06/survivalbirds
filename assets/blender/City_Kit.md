# City kit

The realistic city: everything here is original, built by scripts in this repo.

## Rebuilding
1. `python assets/textures/build_materials.py`: the PBR sets in `assets/textures/materials/`. Upload the maps; their ids live in `default.project.json` (MaterialService).
2. `python assets/textures/build_facades.py`: the facade and foliage atlases and the overlays. Upload them; atlas ids go in `scripts/studio/import_city_kit.luau`, overlay ids in `src/shared/Config/Facades.luau`.
3. `blender -b --factory-startup --python assets/blender/scripts/build_city_kit.py -- .`: exports `assets/export/City_Kit.fbx`.
4. In Studio, import the FBX at scale factor 0.01 with Upload to Roblox on, run `scripts/studio/import_city_kit.luau` in the command bar, and save the selected `CityKit` folder over `assets/roblox/CityKit.rbxm`.

New image uploads take a few minutes to process. Until then surfaces render plain.

## What's in it
| Piece | Use | Triangles |
|---|---|---|
| `Panels/Panel{bays}x{floors}{A,B}` (4x8, 4x4, 4x2, 2x4, 2x2) | Windows on city walls. A has a heavy stone surround, B a plain lintel and sill | 400-3,500 |
| `Panels/ShopA`, `ShopB` | Ground-floor shopfronts, 48 x 12 studs | ~260 |
| `Panels/HouseFront`, `HouseBack` | One-storey house walls | ~300 |
| `Panels/IndustrialFront` | Clerestory glazing, roller door, steel door | ~200 |
| `GrassTall`, `GrassLow`, `Fern` | Ground cover | 110-440 |
| `TreeBroad`, `TreeSlim` | Street and yard trees: tube trunk and branches, leaf cards with cut-out alpha | ~250 |
| `Hydrant`, `TrashCan`, `TrafficSignal`, `UtilityPole` | Street furniture | 60-400 |

A panel's back sits on the wall and it stands off toward Roblox -Z. It is exactly as wide and tall as its name says (12 studs a bay and a floor), so `Dressing.facade` can stretch it to fit. Panels share one PBR atlas, so a wall costs one MeshPart per panel however many windows it has.

## Budget
About 130k parts on the server for the whole map; the client streams about 4,500 near the player and holds 60 fps downtown on the dev machine. Tune trees and grass in `Config/WorldLook.STREET` and `Config/Props.DRESSING`.
