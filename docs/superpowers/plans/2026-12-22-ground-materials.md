# Ground materials: the other nine, and the palette

**Goal:** finish the zone kit's twelve sculpted ground materials with wet twins, wire them to the palette, commit, hand over the export paths, stop.

**Architecture:** each ground is one function in `assets/blender/scripts/build_grounds.py` (split into a second file when it passes 700 lines) that returns a look: a bed height field, a `Pile` of sculpted pieces, a `finish` for the bed's colour, and its target colour. `ground_lib.py` bakes it; `render_grounds.py` renders it. `src/shared/Config/TerrainPalette.luau` names the maps.

**Spec:** the owner's request of 2026-12-22. Approved as the standard the same day: Ballast, Crushed brick, Silt bank (wet silt as it is), at 2048 px.

## Constraints

- 2048 px on 16 studs. Color, Normal, Roughness, Height for the dry ground and its wet twin.
- Shape is modelled. CC0 scans may only be a surface colour layer.
- Measured from saved photos in `docs/references/zones/kit/ground/`, table in `sources.md` first.
- sRGB 30-240, saturation 35% or less (36% for brick), seam step at most 1.25 times the largest step inside, tone sd 6 or more in every dry 64 px block, the same share of its brightness in the wet twin (standing water and the approved wet silt are let off).
- No engine grass blades on any ground (owner, 2026-12-22; first planned for the two meadows). 62 slots at most.
- One Blender job at a time. The zone kit session's halt files and `scripts/studio/*zone*` stay as they are.

## Review focus

- A wet name with no maps: `tools/check_grounds.py` checks that every ground in the palette has all eight files.
- The tile size in the palette and in the bake drifting apart: the spec pins 16.
- Wet twins darkened twice (own maps and the tint): only the two meadows' wet tint darkens, by `WET_MEADOW`.
- Merge with the zone kit's first pass: its old `Ground_<Name>_WetRoughness/_WetNormal` files are removed.
- A repeat visible at standing height: looked for in every `stand` render.

## Tasks

- [x] **1. References.** Two or more photos for each of the nine, looked at, measured, listed with author and licence.
- [x] **2. Bare grounds:** Cinder, DirtySand, Trampled, WetMud. Draft, compare with the photo, fix, final.
- [x] **3. Hard grounds:** OldAsphalt, ConcreteSlab. Same.
- [x] **4. Plant grounds:** ForestLitter (needles, leaves, twigs, cones), RuderalMeadow, DryMeadow (thatch, blades, soil between). Same.
- [x] **5. Palette.** Bring in the zone kit's TerrainPalette config, util and spec from 17b1685; tile 16, own wet maps, `WET_MEADOW` for the meadows; spec first; `bash scripts/check.sh`.
- [x] **6. Close.** Mesh check, roblox-reviewer, commit, export paths and import steps, stop.
