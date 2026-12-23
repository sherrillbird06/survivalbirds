# Zone plants (O0) plan

**Goal:** the five-year foliage kit for every outdoor zone. Test piece first (nettle, burdock and oat-grass
clusters, birch and pine saplings, one mature birch), then the owner's yes, then the rest.

**Approach:** real leaves cut from CC0 scans, stamped on two shared atlases beside parts sculpted in Blender
(burrs, pine shoots, bark). Game meshes are tubes for stems and strips cut to each leaf's alpha, using the
zone kit's `plant_lib` and `sheet_lib` unchanged. 3.57 studs = 1 m.

**Spec:** the owner's brief of 2026-12-22; CLAUDE.md NEW RULES; SHEET: FOLIAGE BY LOGIC (its "20+ years" is
replaced by 5); SHEET: BLENDER BUILD QUALITY.

## Measured from the saved photos (docs/references/zones/kit/plants)

| What | Photo | Number | Build |
|---|---|---|---|
| Mature birch, crown width / height | birch_group | 0.40 | 62 tall, about 24 wide |
| Mature birch, trunk width at the foot / height | birch_group | 0.028 | 1.7 studs |
| Sky seen through the crown | birch_group | about a quarter | open masses, trunk visible |
| Furrowed dark foot | birch_trunks | up to 5-7 studs | OldBark to 6 |
| Young birch, width / height | birch_young | 0.65 | 7.5 tall, 4.5-5 wide |
| Burdock, width / height | burdock | about 1 | 4.8 tall |
| Burdock leaf / plant height | burdock | 1/4 to 1/3 | 1.2-1.9 studs |
| Oat-grass, heads above the blades | oat_grass | top 40% | blades to 3.4, heads to 5.6 |
| Dead stalks above the grass | fallow_year_5_6 | in every square metre | dead stems in every cluster |

Leaf sizes from floras: nettle 10-15 cm, birch 5 cm, burdock to 50 cm. Small leaves are drawn 1.5-1.8 times
life size, so they hold up at 1024 px.

## Tasks

- [x] 1. `fetch_plant_scans.py`, CREDITS, references with sources.md
- [x] 2. `bake_plant_parts.py` (Blender): burrs, pine shoots, bark -> build/plants/parts
- [x] 3. `make_plant_atlas.py`: Weeds and Trees sheets. Checks: albedo 30-240, saturation at most 0.35
- [x] 4. `build_plants.py`: the six test pieces and the far birch, each one mesh under 20,000 triangles;
      prints triangles, size and how much of the drawn area is leaf; qa_check
- [x] 5. `render_plants.py`: lit day renders beside the photos
- [x] 6. `stage_plants.py` + `stage_plants.luau`: a local Studio place with a dense 100 x 100 patch; frame time
      with and without the plants; captures at 5, 25 and 100 studs
- [x] 7. STOP for the owner's yes
- [x] 7a. The owner's "Approve with those fixes" (2026-12-22): lighter, less grey greens (saturation limit 0.35 -> 0.44);
      a less even birch crown; no overlapping faces or loose twigs in the mesh check
- [x] 8. The rest, to the same standard. Every piece one mesh, one sheet, under 20,000 triangles, with a far version
      - Weeds sheet: nettle, burdock, oat-grass, 3 of each
      - Stalks sheet: mugwort 3, goldenrod as spent brown heads 3, weed lines for cracks 4
      - Trees sheet: birch and pine saplings 4 each, birch and pine trees 2 each
      - Broadleaf sheet: aspen, box elder, willow, poplar saplings 4 each; willow and poplar thickets; lime and poplar trees 2 each
      - Cover sheet: moss cushions, moss for roof edges and drips, lichen crusts, leaf litter flat and drifted
- [x] 9. Placement by cause: `Config/ZonePlants` (what grows where), `Util/ZonePlants` (pure: ground, causes -> pieces),
      `Tests/ZonePlants.spec`, `scripts/studio/place_zone_plants.luau`. It reads the terrain slot, since Wet mud and Silt
      bank share a base material
- [x] 10. Full-density patch timed again, renders beside the photos, mesh check on every piece, check.sh, specs
- [x] 11. roblox-reviewer, CREDITS merged with the zone kit's, commit, export list, STOP. Owner approved the full kit for the test plot (2026-12-22)

## Measured for the rest

| What | Photo | Number | Build |
|---|---|---|---|
| Lime, crown width / height | lime_tree | 0.83 | 62 tall, about 48 wide |
| Poplar, crown width / height | poplar_tree | 0.64 | 80 tall, about 48 wide |
| Pine, bare trunk | pine_stand | lower 55% | 70 tall, crown above 38 |
| Willow bush, stems from one foot | willow_bush | about 30 | thickets of 20-26 stems |
| Yellow leaves in litter | litter_birch_boxelder | about 1 in 5 | the same |
| Weeds either side of a crack | pavement_crack | a hand's width | 0.3-0.5 studs |

## What changed on the way

- Swapping near for far is a new controller (`ZonePlantsController`): the place holds each plant as its far version, and
  the client stands a full copy near the camera. A render-fidelity swap can't drop leaf cards at a chosen distance.
- Weeds and saplings also thin out with distance (Config/ZonePlants THIN), each at its own: far weeds were most of a view's triangles.
- The review found that plants could stay hidden after streaming out and back, that one unknown piece stopped the
  controller, that strips were laid across paths, and that wide plants could reach into walls. All four have a test: the
  first two were shown in a play test with the old and new code, the others in the spec.
