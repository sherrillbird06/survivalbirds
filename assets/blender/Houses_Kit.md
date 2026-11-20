# House kit (second pass)

The suburb and Ridge-edge houses, rebuilt to the references of 2026-11-12 (the ivy house, the grimy
interior) on top of build_town.py's walkable houses. It replaces `ReplicatedStorage.Assets.Town`;
`MapService/TownSection` places it, `Config/TownLayout` (generated) holds its colliders, doors and
search spots. No brick, no flat plant cards, no stamped decals.

## What's in it

Seven types, each in three states: kept (no suffix), `Damaged`, `Ruin`.

| Type | Build | Footprint (studs) |
|---|---|---|
| TownRender | two storeys, render | 30 x 22 |
| TownBoard | two storeys, clapboard | 28 x 21 |
| TownRenderWide | two storeys, render, wider | 36 x 23 |
| TownBungalow | one storey, clapboard | 30 x 22 |
| TownTerrace | a terraced pair on a party wall (two homes, two doors), render | 34 x 22 |
| TownFarm | two storeys, clapboard, full-width veranda with railing and steps | 34 x 25 + veranda |
| TownLodge | one storey, board-and-batten timber, steep roof, stone chimney stack, veranda | 26 x 20 + veranda |

- **Kept:** light ivy on one or two faces, grime and moss to its neglect.
- **Damaged:** the roof broken in over an upstairs room (rafters, battens, loose shingles), the
  ceiling under it down on the floor, a window burnt out with soot climbing the wall above it,
  heavier ivy, render and shingles fallen at the foot of the walls, a length of gutter down.
- **Ruin:** the end with the bigger rooms has fallen in: walls end in a ragged line with the block
  core showing below the break, the roof and upper floor stop short with snapped joists hanging,
  furniture up there gone, a rubble mound inside where it came down (blocks you; colliders) and
  a spill outside. No search spots under the fall. The hall and stair always stay whole.

Every house has full interiors (build_town): hall and stair, four rooms a floor, furniture, search
spots (drawers, wardrobes, cupboards, fridge, shelves, boxes, bathroom cabinet; up to six a house,
ten for a terrace pair).

**Fences** (24-stud pieces, posts every 12, run along +X, face +Z; `*B` is damaged, `*Post` closes
a run): FencePicket, FenceBoard (build_town), FenceWall (a rendered block garden wall on a plinth
with copings and piers; B has a stretch knocked down to a stump with its blocks at the foot),
FenceChain (galvanised posts, top rail, the street kit's chain-link; B has a post knocked over and
the mesh sagging). TownSection picks a front (pickets, wall, chain-link) and back (boards,
chain-link) per lot; runs join post to post.

## How it looks right

- **Painted weathering** (`weather_lib.py`): each house gets its own 1024 atlas painted from its
  geometry: rain run from every sill (heaviest off the ends) and eave, rising damp with a soft tide
  line, splash at the foot, dark corners, algae by the downpipes, render spalled to the base coat or
  clapboard paint lifting along the boards (timber silvers and rots at the foot), soot over a
  burnt window. Roofs get moss cushions (thicker toward the eave and on the back slope), lichen and
  water tracks. Inside walls and ceilings get their own atlas: grubby above the skirting, damp and
  tide marks, brown leak stains with drying rings, mould in the top corners. The atlas lies over
  the built-in Plaster / WoodPlanks / RoofShingles as a thin alpha shell, so close-up detail stays.
- **Modelled ivy** (`ivy_lib.py`): vines grown up the walls from clustered roots into mats, round
  the windows (never over the glass) and doors, fanning out under the eaves; lobed leaves with a
  raised midrib from a 16-colour atlas (11 greens, a few turned); woody stems at the foot.
- **Litter is geometry:** papers lying curled, plaster lumps, drifts of dead leaves by open doors
  and broken windows (the same leaf mesh, brown cells).
- **Upholstery and appliances** have chamfered edges (no more crates).

## Rebuilding

1. `blender -b --factory-startup --python assets/blender/scripts/build_houses.py -- .` builds every
   house and fence, writes `assets/export/houses/Houses_<Type>.fbx` (and `Houses_Fences.fbx`), the
   painted textures to `assets/textures/houses/`, and `src/shared/Config/TownLayout.luau`. Pass asset
   names after `.` to build just those (for judging; it then skips the layout).
2. Upload each FBX as a Model (Open Cloud Assets API) and each texture as an image.
3. In Studio: put `scripts/studio/house_looks.luau` in ServerStorage as the ModuleScript
   `HouseLooks`, insert each uploaded model into the workspace named `HouseKit_<Type>`, fill OWN in
   `scripts/studio/import_houses.luau` with the texture ids, run it in the command bar, and save the
   selected folder as `assets/roblox/Town.rbxm`.

To judge before uploading: serve the repo root on localhost (`python -m http.server 8769`) and run
`scripts/studio/stage_mesh.luau` in a place that allows localhost HTTP; it builds the JSON meshes
and raw textures build_houses.py leaves in `assets/export/houses_json/` as EditableMeshes.

## Uploaded (2026-11-20)

Models (Open Cloud, owner account): `assets/export/houses/uploaded.txt`. Textures:
`assets/textures/houses/uploaded.txt`; the ids are also in `scripts/studio/import_houses.luau` (OWN).
A rebuild that changes only geometry keeps the textures byte-identical (their noise is seeded by
asset name), so only the models need new revisions (PATCH the same asset ids).

## Rules learned

- A part with an alpha SurfaceAppearance must sit at Transparency 0.02 or more: at 0 the engine
  cuts the alpha at 0.5, and soft grime turns into hard black stickers.
- An Open Cloud FBX upload comes in scaled up (~57.6x) and turned toward the camera; `settle`
  in house_looks.luau puts it back from the kit's 0.2-stud Origin marker.

## Budget

About 12-23k triangles of building per house plus 5-40k of ivy (most in the ruins), in 40-50
meshes; three 1024 textures per house (six for a terrace pair) and one shared leaf atlas. Same-type
houses share meshes, so a street of them instances.

## For the code side

- New house kinds and states, picked in `TownSection.pick` (types weighted 3/3/2/2/2/1/1; states
  kept 45 %, damaged 40 %, ruin 15 %).
- New fence styles `Wall` and `Chain` (`TownSection.fence`, `TownSection.lotStyles`); City.luau
  picks them per lot; a gate only hangs in a picket front.
- Palette: the green-tinted paints are gone; timber gets stains and a dark trim.
