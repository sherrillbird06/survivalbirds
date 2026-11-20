# AFTERGROWTH: cloud handoff

Read this whole file before doing anything. It's the state of the project as of 2026-11-04 and the
list of what's left, written for a Claude session working in a cloud environment while the owner
is away from their Windows PC.

## 1. What the game is

AFTERGROWTH is a Roblox open-world survival looter-shooter: Rojo, strict Luau, Selene, StyLua, a
4 km generated map built at server start (`src/server/Services/MapService`), human factions and
creatures, quests, loot, extraction and PvP. The original brief is in the owner's Downloads folder
and is not in the repo; `CHANGELOG.md` and `DECISIONS.md` record everything built from it.

## 2. What the cloud environment can and can't do

**Can:**
- Edit Luau, Python and docs.
- Run `scripts/check.sh` (StyLua, Selene, luau-lsp). Install the tools with `rokit install`, then
  `wally install`.
- Run `rojo build -o build/test.rbxlx`.
- Run the texture painters with Python 3 (`pip install pillow numpy`).
- Run the Blender generators headless. Install a Linux Blender (4.2 or newer; the scripts were
  written against 5.2) from blender.org, then run
  `blender -b --factory-startup --python assets/blender/scripts/<script>.py -- .`.
  Each script renders preview PNGs into `assets/blender/previews/`. **Look at those previews
  yourself before calling a model done.** That's the only visual check available in the cloud.

**Can't, so leave these for the owner's PC:**
- Roblox Studio and the Studio MCP: no importing FBX, uploading images or audio, playtesting or
  in-game screenshots.
- The Blender MCP and desktop control.
- Asset uploads. Don't ask for, store or paste a Roblox Open Cloud API key.

So the cloud loop is: change a generator, run it, inspect its preview renders, run the checks,
commit. Anything that needs Studio goes in the **Needs the PC** list in section 7, with exact steps.

## 3. The owner's standing rules

- **Characters** stay recognizable blocky Roblox avatars (Clover RPG, GPO and Rogue Lineage as
  references) in modern clothes: t-shirts, hoodies, polos, jackets. No realistic bodies.
- **World look:** bleak, overcast, overgrown, muted colours. The quality bar is the benchmark
  street in Flooded Downtown, at `Config/Benchmark` CENTER (528, 0, 240),
  `assets/blender/scripts/build_benchmark.py`. Everything is meant to reach that level. The rest of
  Downtown outside that crossing does **not** meet it yet.
- **Models:** all original, made with the Blender scripts. No Creator Store models. The one
  exception is catalog **hair**, which the owner asked for.
- **Real geometry, not cosmetic fixes:** better silhouettes, construction, materials and terrain.
  Don't add props or decals to hide weak models, and don't add quantity without quality.
- **Death** cuts straight to black. **No hit or pain sounds.** The owner removed them, so don't
  re-add them without asking.
- **Never publish anything, submit to the Marketplace or spend Robux** without the owner's
  approval.
- **Honesty:** don't claim something looks right or works unless you've checked it. In the cloud,
  "checked" means a preview render or a passing check, never a playtest. Say plainly what's
  unverified.
- **Code:** data-driven config in `src/shared/Config`. Match the surrounding code's comment density
  and naming. Keep `--!strict`.

## 4. State of the work

Nothing since commit `afd6ca4` was committed before this handoff. The handoff commit holds all of
it. Version is still 0.10.3, and `CHANGELOG.md` and `DECISIONS.md` haven't been updated for this
work.

### Done and checked in live play on the PC
- **Ragdoll deaths:** bodies fall with the hit and settle (`CorpseService`), up to 12 bodies kept
  for 90 s. The player's body stays after respawn.
- **Damage feedback:** direction arcs, red edge, camera kick and flinch. Player death cuts to black
  (`HudController/DamageFeedback`).
- **NPC fairness and reactions:** NPC fire is budgeted (four NPCs take about 4.5 s to kill an
  unarmored player). NPCs stagger when hit.
- **Weapon handling:** a two-hand IK pose (`Util/Pose`, `Config/WeaponHolds`), shoulder camera
  (`Config/Camera`), reload and draw motion, and weapons slung on the back and thigh.
- **Shot effects:** by surface (`VfxController`, `Config/Effects`), with pooled bullet holes and
  blood.
- **Audio:** 26 original synthesized sounds (`assets/audio/build_audio.py`, ids in
  `Config/Audio`), wired to game events. **Nobody has listened to them yet.**
- **HUD:** slimmer, with 3 slots.
- **Clothing:** original painted Shirt and Pants templates (`assets/clothing/build_clothing.py`,
  ids in `Config/Appearance` CLOTHING), on players and NPCs.
- **Catalog hair:** loaded through `Util/CatalogHair` (HumanoidDescription), on players and NPCs.
- **Gear models:** Blender gas mask, satchel, rucksack, R-4 carbine and P9 pistol
  (`build_gear.py`). They're imported as `assets/roblox/Gear.rbxm` and `Weapons.rbxm`, and are on
  characters in game.
- **Main menu:** grey and smaller, with the tagline removed. Quest names are smaller.
- **Map build timeout fixed:** the build now yields as it goes (`MapService/Breathe`) and attaches
  each district separately.

### Built in source but NOT in the game yet (needs the PC)
- Nothing outstanding from the forest, street or flora kits: all three are imported (`Wild.rbxm`, `StreetKit.rbxm`, `Flora.rbxm`).
- **The published place must be rebaked** before it shows any of 0.11.0 (see section 7, step 1).

### Not tested at all
- Two-player multiplayer sync.
- Phone controls.
- A full playthrough.
- Saves. The owner published the place as "Aftergrowth test", placeId 108937878322735.

## 5. Asset audit (from an in-game tour, 2026-11-01)

| Asset | Verdict | Why |
|---|---|---|
| Benchmark street (Downtown crossing) | KEEP | This is the bar |
| Generic city blocks (`City.luau`, `Kit` facades): Downtown outside the benchmark, Financial, Hospital, Contested | REBUILD | Flat boxes with painted windows |
| Suburb houses (`Kit.house`) | REBUILD | Boxes with a roof. Replace with the new House model and variants of it |
| Industrial, Port, Rail Yard buildings | REBUILD | Blank boxes |
| Old blob trees across the map (`Kit.tree` / Dressing) | REBUILD | Replace with the v3 forest kit |
| Cabin (wild kit) | IMPROVE | Solid log construction. Interior and roof read fine |
| Camp (wild kit) | IMPROVE | Sparse. Needs more lived-in detail |
| Terrain everywhere outside the benchmark | IMPROVE | Flat slabs of one material |
| Character gear and gun models | IMPROVE | The owner said they "look horrible". Deferred: "don't worry about that now" |

## 6. Work for the cloud, in order

Commit after each step, with a clear message and this trailer:

```
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

1. **Make the build safe until the PC import.** Have `WildSection` keep the old trees when a model
   named in `Wild.SCATTER` is missing from `Assets.Wild`. Only drop
   Trunk/TreePine/TreeBroad/TreeSlim/TreeDead when the replacements exist. Make the
   `SetBaseMaterialOverride` call conditional on `MaterialService:FindFirstChild("AG_ForestFloor")`.
   Then make `scripts/check.sh` pass. StyLua and Selene are clean, but luau-lsp reports about 20
   strict-type errors (mostly nil narrowing) that CI would fail on. They're in:
   - `Util/Pose`
   - `CorpseService`
   - `VfxController`
   - `SoundController`
   - `GlassController`
   - `PoseController`
   - `MovementService`

   The game runs with them. Fix them without changing behaviour.
2. **Finish the forest kit.**
   - **House chimney:** the stack is broken into two offset pieces. Replace it with one exterior
     stack outside the right gable at x = w + 1.9, y = 4.5:
     - widest at the base (3.6 x 7, z -1 to 12)
     - stepped in at the eaves (3.2 x 5.6, to z 15)
     - narrow above (2.6 x 4.4, to z 37)
     - a stone cap and two clay pots on top
     - one collider over the whole stack
   - **Oak trunks:** make them thicker. Radius 3.5 / 3.0 / 4.2 for oaks A, B and C. Root radius
     factor 0.42 instead of 0.3. Raise the oak `trunk` collider widths in `Config/Wild` to
     8.4 / 7 / 6.
   - **Review every preview render.** Fix anything that reads as placeholder: card clumps that
     look like squares, thin canopies, floating pieces.
3. **Rebuild the suburb house set.** Make 3–4 distinct house types from the `house()` construction
   helpers (`wall`, `siding`, `window`, `casing`):
   - a single-storey bungalow
   - a brick-fronted two-storey
   - a burnt-out shell
   - the existing frame house
   Then make `City.luau` / `Kit.house` place them as models instead of greybox when
   `Assets.Wild` (or a new `Assets.Town`) has them, with the greybox kept as the collider and
   cover.
4. **Rebuild the generic city facades** to the benchmark standard. Reuse
   `build_benchmark.py`'s bay and facade pieces as instances, and add variation in height,
   facade, damage and roofline. This is the biggest job. Do one representative block per
   district style first and stop there for the owner to approve.
5. **Industrial, Port and Rail Yard:** start with a warehouse, a container stack with real
   corrugated geometry and doors, and a rail shed, each as one model with variants.
6. **Terrain beyond the Ridge:**
   - forest-floor style relief and material variety around every district
   - verges, ditches and worn paths along roads
   - more vegetation in Flooded Downtown: cracks, kerbs, lots, building feet
   Use the v3 ground cover. Quantity never stands in for quality.
7. **Housekeeping:**
   - Bump `Config/Game` VERSION to 0.11.0 and add `PATCH_NOTES`.
   - Write the CHANGELOG and DECISIONS entries for everything in section 4.
   - Update `assets/blender/*.md` docs for the gear and wild kits.

## 7. Needs the PC (write the exact steps here as you add to it)

1. **Publish a baked place.** `rojo build -o build/release.rbxl`, open it in Studio, run
   `scripts/studio/bake_map.luau` in the command bar (about two minutes), save, then publish from
   that file. Servers then start in seconds. Rebake after any change to `Config/Map`,
   `Config/Wild`, `Config/Fill` or anything in `Services/MapService`.
2. **Re-tune weapon holds** for the Blender rifle and pistol (`Config/WeaponHolds`). The rifle's
   foregrip is now at Handle-relative z -1.12. Also re-check sprint visibility and the left-hand
   gap.
3. **Listen to all 26 sounds and the district beds** and replace any that sound bad.
4. **Test multiplayer and phone** with friends on the published place.
5. **0.11.2 town houses and city buildings:** `build/release17_baked.rbxl` is the latest bake
   (741k parts, with the blue dusk look and overgrown yards: town houses with searchable furniture, the modelled city buildings with ground
   floors you can walk into, and the foggy-street dressing of ivy, graffiti, crowd barriers and
   skybridges). It was
   playtested in Studio: the server starts, every house walks (stairs included), fences block,
   gates pass, the forest air crossfades, and it holds about 60 fps on a street, in a house and
   in the forest. Publish from that file once two players and a phone have been tried.
   Studio throttles to 15 fps when its window isn't focused, so measure frame rate with it in
   front. Rebuilding the kits is in `assets/blender/Town_Kit.md`, `City_Buildings.md` and
   `City_Dressing.md`; texture ids live in the matching `scripts/studio/import_*.luau`.
6. **The world build (steps 1-10 of `docs/WORLD_BUILD_PROMPT.md`):** `build/release18.rbxl` is the
   latest bake (865,643 parts, built in 91 s), with every kit in it (Town, Yard, Ridge, District,
   Landmarks, Military, Hub, Metro).
   - **Playtested in Studio, by script:**
     - the server starts on the baked map with no errors from the new code;
     - you spawn in the Undercroft at the configured spot;
     - every trader, active giver, stash, wardrobe and workbench is tagged;
     - Vault 7: the card, the swipe and the way in work. You arrive standing on the stair landing inside the Bunker zone, and the floor runs on unbroken to the vault (about 64 studs). The 8 lockers are tagged and dressed, and the exit hatch's spot behind the bunker is open ground;
     - both landings, Haven and the vault sit at ground level, and no city building is inside the vault's clearing;
     - every metro line has a clear walking line down its middle, and a player stands steady mid-tunnel.
   - **Not checked:**
     - Nothing was seen in play: the PC locked during the playtest, and a locked Windows session stops Studio rendering, so frame rate and looks in the game's lighting weren't checked.
     - Two players and a phone.
   - **Streaming:** the client held about 8k parts on a street, 9k in the forest, 12k downtown and 18-19k in the Undercroft, at Vault 7 and in a metro station. That is far over the brief's greybox figure of 800-1,400, so it needs a frame-rate check with Studio in front before publishing.
   - **A death at Central station:** a player teleported to its centre died within seconds. Most likely this was the station's PackHunter spawn. Re-tested away from the spawn, they stood unharmed.

## 8. Where things are

| What | Where |
|---|---|
| Map build | `src/server/Services/MapService/` (`init`, `Ground`, `City`, `Regions`, `Sites`, `Landmarks`, `BenchmarkStreet`, `WildSection`, `Breathe`) |
| Forest config | `src/shared/Config/Wild.luau`, generated `WildLayout.luau` |
| Blender generators | `assets/blender/scripts/` (`build_benchmark`, `build_wild`, `build_gear`, `build_props`, `build_city_kit`, creatures) |
| Texture painters | `assets/textures/` (`build_benchmark_tex`, `build_kit_tex`, `build_wild_tex`, `build_materials`) and `assets/clothing/build_clothing.py` |
| Studio import steps | `scripts/studio/import_*.luau` |
| Uploaded texture ids | top of each `scripts/studio/import_*.luau`, plus `default.project.json` MaterialVariants |
| Characters | `src/shared/Util/Look.luau`, `src/shared/Config/Appearance.luau`, `src/server/Services/AppearanceService.luau` |
