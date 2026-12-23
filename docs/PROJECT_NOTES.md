# AFTERGROWTH: project notes

The standing rules, how a release is made and tested, what's still open, and where things are.
This replaces `docs/CLOUD_HANDOFF.md`, retired on 2026-11-20 once its work was done or moved here.
`CHANGELOG.md` and `DECISIONS.md` record what was built and why.

## The owner's standing rules

- **Characters** stay recognisable blocky Roblox avatars. `docs/ART_DIRECTION.md` sets how
  they're dressed and finished.
- **World look:** bleak, overcast, overgrown, muted colours. The quality bar is the benchmark
  street in Flooded Downtown (`Config/Benchmark` CENTER (528, 0, 240),
  `assets/blender/scripts/build_benchmark.py`). Everything is meant to reach it: no brick
  houses, no low-poly, no flat alpha-card plants, no green camouflage paint.
- **Models** are all original, made by the Blender scripts in `assets/blender/scripts/`. No
  Creator Store models. The one exception is catalog hair, which the owner asked for.
- **Real geometry, not cosmetic fixes:** better silhouettes, construction, materials and
  terrain. Don't add props or decals to hide weak models, and don't add quantity without
  quality.
- **Death** cuts straight to black. **No hit or pain sounds:** the owner removed them, so don't
  re-add them without asking.
- **Never publish anything, submit to the Marketplace or spend Robux** without the owner's
  approval. Don't ask for, store or paste a Roblox Open Cloud API key.
- **Honesty:** don't claim something looks right or works unless you've checked it. Say plainly
  what's unverified.
- **Code:** data-driven config in `src/shared/Config`. Match the surrounding code's comment
  density and naming. Keep `--!strict`. `scripts/check.sh` runs StyLua, Selene and luau-lsp.

## Making a release

The game is four places in one universe, "Aftergrowth test" (10774291668), sharing one save
(`Config/Areas`): the Undercroft hub is the root place everyone joins, and each surface area is
its own place, because the whole world (1.29M instances) is too big for one Roblox server.

| Place | Id | File | Bake |
|---|---|---|---|
| Undercroft (root) | 108937878322735 | `build/releaseN_Hub.rbxl` | none (no surface) |
| North | 140179572641435 | `build/releaseN_North.rbxl` | `Map.AREA = "North"` |
| Suburbs | 98189781351839 | `build/releaseN_Suburbs.rbxl` | `Map.AREA = "Suburbs"` |
| South-east | 122622400293596 | `build/releaseN_SouthEast.rbxl` | `Map.AREA = "SouthEast"` |

1. `rojo build -o build/releaseN_<Area>.rbxl` once per place (binary). Run `bash scripts/check.sh`
   first: it fails while the tester kit (`src/server/Config/TestMode.luau`) is switched on. For a
   test build with it on, publish all four places together.
2. For each area: open its file in a **fresh** Studio session, set `Map.AREA` in
   `ReplicatedStorage.Shared.Config.Map`'s source to the area *before anything requires Map*
   (Studio caches modules per session: a reused session bakes stale code), run
   `scripts/studio/bake_map.luau` (~2 min: it builds the whole world, crops it to the area and
   closes its borders), check `Workspace.Map`'s `Area` attribute and the area's shelter spawn, save.
3. Publish each file over its place: **File > Publish As** → Aftergrowth test → the place (they're
   named "GIMMEYOCHAIN's Place: 11272026_1/2/3" = North/Suburbs/South-east until renamed) →
   Overwrite. Then restart the game's servers so nobody is sent from a new build to an old one.
4. Rebake every area after any change to `Config/Map`, `Config/Wild`, `Config/Fill`,
   `Config/Areas` or `Services/MapService`: a server trusts a baked map and never rebuilds it.
5. **When the map hasn't changed, sync instead of rebaking** (release 27 did this): open the last
   release's `build/releaseN_<Area>.rbxl`, run `scripts/studio/sync.luau` (it copies every script
   from the repo in), set `Map.AREA` again (the sync copies the repo's default in: the Undercroft
   needs `"Hub"`, or its server tries to build the whole world and times out on start), delete any script the repo no longer
   has (sync never deletes: release 27 removed `AirController` by hand), and save it as the next
   release. MapService's look (skybox, lighting) is applied at server start, so a synced file picks
   up its changes without a rebake.

Travel in Studio: a test of one of the game's published places (opened from Roblox, so `game.GameId`
is the game's) really teleports, and Roblox opens the destination as a new test server; a local
file can't, and a train or gate there says "WOULD TRAVEL TO …" (`Util/Travel.canTeleport`). Release
30 checked it: from the published hub, the departures board's Haven train landed at Haven station
in the Suburbs place. Since release 31 the surface places run the same travel code. The QA hook's
`board`, `climb`, `down` and `travelling` drive trips (Studio's synthetic key presses don't trigger
prompts). Publishing over a place fails while anyone has it open in Studio (it's a Team Create
place): close those sessions first. After Publish As from a local file, Studio may reopen that
window as a Team Create session of the published place: close it too. In the Publish As dialog
the experience search box ignores typed text (scroll to the "Aftergrowth test" tile instead), and
its place list leaves out `_1` (North): type `11272026_1` in the place search box. Publishing all
three surface files in one sitting ran Studio low on memory and one window crashed on close (a
driver error); close each release file once it's published.

Release 32 (2026-12-17, the Suburbs only, at the owner's go-ahead): `rojo build` at commit 6f6d11e,
`Map.AREA = "Suburbs"` set before anything required Map, baked fresh (217 s; 702,466 instances;
1,977 houses tagged, 25,189 foliage meshes at RenderFidelity Performance, furniture casting no
shadows), Game.luau kept at the committed 0.19.0, play-tested (the baked map loaded, 37 server and
41 client modules started) and published over `_2`. It ships everything baked since release 28 in
the Suburbs: the roads and overgrowth, the upstairs fixes, whole-model streaming, near-camera
furniture and the lighter foliage. The hub, North and South-east still run commit 64d5f57; no save
format changed between them (DataService untouched). Saved as
`.claude/worktrees/elastic-robinson-aa6169/build/release32_Suburbs.rbxl`. Servers not restarted from
here.

Release 31 (2026-12-10, the three surface places, at the owner's request): release 28's North,
Suburbs and South-east files synced to commit 64d5f57 (everything since release 28: the combat HUD,
gun and hit feel, vault and mantle wiring, the travel fixes), `Map.AREA` set to each area, Game.luau
kept at the committed 0.19.0, and published over `_1`, `_2` and `_3`. Code only: their baked maps are
still release 28's, so the road work since then (and its held 0.20.0 note) ships with the next
rebake. Each file was play-tested first (the baked map loaded, 37 server and 40 client modules
started). Saved as `build/release31_{North,Suburbs,SouthEast}.rbxl`. All four places now run the
same code.

Release 30 (2026-12-10, the hub only, from the owner's bug report): release 29's hub file synced to
commit 1b4d9ce (trains really leave in Studio tests of the published places; an enamel departures
board listing every stop on the south wall by the spawn, a STAIRS UP TO HAVEN plate, and the vault
and mantle wiring, idle until their clips are uploaded),
`Map.AREA = "Hub"`, Game.luau kept at the committed 0.19.0, and published over the Undercroft. Saved
as `build/release30_Hub.rbxl`.

Release 29 (2026-12-10, the hub only, at the owner's request): release 28's hub file synced to the repo
(commit d40c77b: the combat HUD, gun and hit feel, the shot tails, the blade whoosh on its marker,
the K-91's moving bolt), `Map.AREA = "Hub"`, Game.luau kept at the committed 0.19.0 (the held
0.20.0 note describes the roads, which only a rebake of the surface places ships), and published
over the Undercroft. The surface places still run release 28; no save format changed between them.

The live game (still private: you, collaborators and invited early testers) runs release 30's
hub and release 31's surface places, all at commit 64d5f57. Their maps were last baked in release 28
(0.19.0, the Undercroft rebuilt as a lit metro station), published to all four places on 2026-12-04
(releases 26 and 27, 0.17.0 and 0.18.0, earlier the same day): Undercroft, North (288k instances), Suburbs
(565k), South-east (427k). Its servers weren't restarted from here (the Studio assistant has no
`universe:write` scope): restart them from the Creator Dashboard if anyone is playing. Baking the Suburbs needs about 7 GB free: it crashed Studio once with
4.5 GB free. The trips between places still need a
live run by a player.

Studio throttles to 15 fps when its window isn't in front, so measure frame rate with it in
front. A locked PC stops Studio rendering: screenshots and GUI clicks fail, scripts keep running.

## The air and the encounters (0.15.0)

- **Radiation by district** (`Config/Radiation.DISTRICT_LEVEL`): clean (Suburbs, Hospital, Ridge),
  light (Reservoir, Rail Yard, Downtown, Port), hot (Financial, Industrial), deadly (Contested),
  and the vault's own 4. Shelters (Safehouse, Clinic, Shelter zones) are clean air. The server sets
  `SafeAir` (no radiation here) for the HUD, sounds and watch; `CleanAir` still means underground
  (trading).
- **Loot by air** (`Config/Loot.LEVELS`): the worse the air, the fuller and better the containers,
  with an extra gun in hot and deadly air and an extra filter at every level.
- **Encounters** (`Config/Encounters`, `EncounterService`): a group turns up 140-220 studs from a
  player it's been quiet around for 75-120 s, picked by the air; it slips away when nobody is within
  900 studs for 30 s. Not in the Undercroft or on the dev range.
- **Load at the cap** (2026-12-03, Studio play on the baked North, QA `encounter` 12): server and
  client frame time stayed at 16.7-16.8 ms (worst 33 ms while they spawned); the 12 groups added
  ~8,000 instances (~650 a group), all gone once they left except the corpses, which go in 90 s.
  Studio's combined memory rose ~500 MB (client rendering included). Not measured: many clients
  on one live server (this PC has ~6 GB free, too little for a server and several clients).

## Testing

- **Scripted QA:** `ServerStorage.AG_DevQA:Invoke(command, ...)` in Studio; the commands are
  listed at the top of `Services/DevQaService.luau`. `"@Player2", command, ...` runs one as that
  player. Wearables: `grant`, id, rarity, `"issued"` makes a piece of issued kit; `roll`, id, stat,
  value sets a rolled effect (radResist, concealment, armor, carry) on a carried item; `profile`
  marks ISSUED stacks; `tests` runs the specs.
- **Specs:** pure rules have specs in `src/server/Tests` (`*.spec.luau`, `Spec.luau` runner). In
  Edit: sync (`scripts/studio/sync.luau`), then `scripts/studio/run_specs.luau` posts the result;
  `tools/spec_result.py` reads it.
- **Two players:** Studio's Test > Clients and Servers with 2 players. Without the GUI: copy the
  place over `%LOCALAPPDATA%\Roblox\server.rbxl` (the test server loads that file, whatever
  `-localProjectFile` says), then start
  `RobloxStudioBeta.exe -task StartServer -localProjectFile <place> -placeId 0 -universeId 0
  -creatorId 0 -creatorType 0 -port 53640 -numTestServerPlayersUponStartup 2`. The server starts
  both clients itself, and the Studio MCP reaches all three. The baked map needs about 7 GB free.
- **Controller:** plug an Xbox or PlayStation pad into the PC; Roblox treats it the same as a console. The layout is in `Controllers/GamepadController.luau` and `Config/Input`.
- **Phone:** Studio's device emulator (Test > Device). On any client, a `ForceTouchControls`
  attribute set on the player by the server builds the touch layout on a PC; Roblox's own
  thumbstick only appears on a touch device or the emulator.

## Still open

- **Try the published game for real** (release 26, published 2026-12-04, still private): the trains and gates between places, a phone,
  two people on a live server, and saves (Studio has no data access, so leave and rejoin).
- **Phone:** seen at phone size in Studio's device simulator (iPhone XR, landscape, 2026-12-03):
  the touch layout fits clear of the notch and BAG opens the bag with its touch buttons. The menu's
  logo and the bag's loadout column slid under Roblox's top-bar buttons there: fixed (Util/SafeTop).
  Not yet on a real phone.
- **Looks in play** of the Rail Yard and Port kit: placed and walked by script, not yet seen.
- **Weapon holds:** the left hand stays on the rifle's foregrip standing, walking and sprinting
  (within 0.3 studs, measured 2026-12-03).
- **Sounds:** levels were measured against each other and the death grunt brought down; nobody
  has listened to them all yet.
- **Terrain beyond the Ridge:** verges, ditches and worn paths along roads; relief and material
  variety round the districts; more growth in Flooded Downtown (cracks, kerbs, lots, building
  feet). It needs to be seen as it's built, so it waits for the PC.
- **From the 2026-11-01 asset audit, not re-checked since:** the wild kit's cabin and camp want
  more lived-in detail; character gear and gun models were deferred by the owner.

## Where things are

| What | Where |
|---|---|
| Map build | `src/server/Services/MapService/` (`init`, `Build`, `Ground`, `City`, `Regions`, `Sites`, `Landmarks`, `Buildings`, `Fill`, `BenchmarkStreet`, `WildSection`, `Breathe`) |
| Map and forest config | `src/shared/Config/Map.luau`, `Wild.luau` and the generated `*Layout.luau` files |
| Blender generators | `assets/blender/scripts/` (one `build_*.py` per kit, plus creatures and gear) |
| Kit notes (pieces, where they go, triangles) | `assets/blender/*_Kit.md`, `City_Buildings.md`, `City_Dressing.md`, `Benchmark.md` |
| Kits in the game | `assets/roblox/*.rbxm`, served as `ReplicatedStorage.Assets` |
| Studio import steps and uploaded texture ids | `scripts/studio/import_*.luau`, plus `default.project.json` MaterialVariants |
| Texture painters | `assets/textures/` and `assets/clothing/build_clothing.py` |
| Characters | `src/shared/Util/Look.luau`, `src/shared/Config/Appearance.luau`, `src/server/Services/AppearanceService.luau`, `src/server/Util/AvatarLook.luau` (face, skin, hair from the avatar) |
| Wearables | slots and clothing in `src/shared/Config/Items.luau`, the issued kit and caps in `Config/Wearables.luau`, what shows in `Config/GearLooks.luau`, NPC outfits in `Config/Factions.luau` `wear` + `Util/Outfit.luau`; design `docs/superpowers/specs/2026-11-26-wearables-design.md` |
| Gas masks | the rarity table `src/shared/Config/Masks.luau`; built by `assets/blender/scripts/build_masks.py` (owner's OBJs in `assets/models`), uploaded, then `scripts/studio/import_masks.luau` (model and map ids) makes `Assets.Gear.<Mask…>`; design `docs/superpowers/specs/2026-11-26-gas-masks-design.md` |
| Undercroft and Haven | `src/server/Services/HubService.luau`, `src/shared/Config/Hub.luau` |
| Vault 7 | `src/server/Services/BunkerService.luau`, `src/shared/Config/Bunker.luau` |
| Spawns, hatches and doors (arrivals) | `src/server/Services/SessionService.luau`, `src/server/Util/Arrival.luau` |
| Release bake | `scripts/studio/bake_map.luau`, `build/releaseN.rbxl` |
