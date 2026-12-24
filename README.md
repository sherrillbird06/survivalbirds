# AFTERGROWTH (working title)

Open-world PvEvP survival looter-shooter for Roblox, set in an overgrown, collapsed city.
Built with Rojo + Wally, strict Luau everywhere.

## Setup

1. Install [Rokit](https://github.com/rojo-rbx/rokit), then the pinned toolchain: `rokit install`
2. Install packages: `wally install`
3. Live-sync into Studio: `rojo serve`, then connect with the Rojo Studio plugin.
   Or build a place file: `rojo build -o build/aftergrowth-dev.rbxlx` and open it in Studio. Use a new file name each time: Studio saves the open place back over its file when the window closes.

## Main menu and characters

Joining opens the main menu. PLAY opens the character creator the first time (Q/E tabs, W/S rows,
A/D or click to change, drag to rotate, wheel to zoom, 1-3 poses, R randomize, Enter save), then
deploys you to the Haven safehouse; CONTINUE deploys straight away. Change your look later at the
wardrobe in any safehouse. Looks are cosmetic only and come from `Config/Appearance.luau`;
characters (and every human NPC) are styled as Roblox avatars, with clothing drawn on the blocky
body and only accessories standing off it.

## PvP

Safehouses are safe. Out in the world, shooting another player who isn't rogue makes you Rogue:
everyone sees you, there's a bounty on you, and you drop part of your loot if you die. Inside the
walled Contested Zone PvP is always on and the loot is better, but gear found there is
contaminated until you take it home. The only way out is by train: reach a station, wait for its
train (everyone hears the horn and gets a line of text as it comes in), hold F on the platform to
board and stay there until it leaves. Rules live in `src/shared/Config/Pvp.luau` and
`src/shared/Config/Trains.luau`.

## Factions and the manhunt

Four human factions share the city:
- Scavengers rush and flank.
- Militia hold the Financial Ruins and throw grenades.
- Cultists in robes and bone masks ambush with machetes and firebombs in the Ridge woods and hospital grounds.
- Raiders only come out at night.

A day lasts 30 minutes. Press M for the manhunt board: the season's weekly Scout objectives,
High-Value Targets to hunt (Rust, Colonel Hask, the Lantern Mother, Nightjar), your bounties and
assignments, and a map of the city.

## Creatures

- **Ashjaws** hunt in packs and howl for help.
- **Longshanks** stalk you through the metro and the night streets, and strike when you look away.
- **Shellbacks** guard the river. Their front carapace shrugs off bullets, so shoot the glowing sacs on the back.
- **Gloamcrawlers** swarm in the dark. Press L for your flashlight: they recoil from the beam and take extra damage while lit.
- **Feral hordes** of mutated humans rush anything that moves.
- **Delvers** lie buried under the metro tunnels and burst out beside you.
- **The Siltmaw** hunts anyone swimming in the river: stay on the bridges.
- **The Skyharrow**, a winged world boss, roosts on the tallest roofs and snatches people off open ground. It crashes down every time it loses a quarter of its health; shoot it while it's carrying someone to make it let go.

The flashlight battery lasts 4 minutes and recharges while it's off. Design notes for each
creature (lore, weak points, behaviour, budget, import steps) are in `assets/blender/Creature_*.md`.

## World

The server generates the map greybox at startup from `src/shared/Config/Map.luau` (seeded, so it's
the same every time; ~4 s): a 4 x 4 km square with 11 districts, terrain, landmarks, a metro, and
every tagged site and spawn. You spawn at the Haven safehouse on the suburbs' east edge
(Quartermaster, stash, ammo). Dr. Brandt's clinic is downtown; the radio tower is on the ridge
(north-west), the water purifier on the river's east bank, the Fuel Depot control point in the
industrial district, Rust's yard in the rail yard (north-east), and the hospital annex in the
south. The district layout diagram is at the top of `Config/Map.luau`. Enemy squads and Ashjaw
packs fill their spawns when you come within ~650 studs and are removed again when nobody is near.

The greybox is dressed with a Blender prop kit (`assets/blender/Props_Kit.md`):
- wrecked cars and police cruisers, barriers, sandbags, shipping containers and crates
- trees, street lamps, dumpsters and barrels
- ivy, moss, bushes, grass, spore fungus, and rubble around ruins

Without `Assets.Props` the map falls back to the plain greybox. Tune densities in
`src/shared/Config/Props.luau`.

Set `Map.WORLD = "DevRange"` in `Config/Map.luau` to get the old compact test range in Studio
instead: traversal obstacles, training dummies, an AI arena, an Ashjaw pack and small versions of
every quest site.

For automated playtests, Studio also gets `ServerStorage.AG_DevQA` (a server-only BindableFunction;
see `Services/DevQaService.luau`) that drives the live services: `profile`, `grant`, `drop`,
`kill`, `search`, `hurt`, `teleport`, `quest`, `quests`, `emit`, `activity`. Studio's command bar has its own module cache, so requiring a
service there gives a fresh copy, not the running one.

## Checks

`bash scripts/check.sh` runs what CI runs: StyLua format check, Selene lint, and luau-lsp strict
type analysis (needs `wally install` first).

## Layout

| Path | Rojo target | Contents |
|---|---|---|
| `src/shared` | `ReplicatedStorage.Shared` | `Types`, `Loader`, `Config/*` (data only), `Net` (typed remotes), `Util/*` |
| `src/server` | `ServerScriptService.Server` | `Services/*` — authoritative systems |
| `src/client` | `StarterPlayerScripts.Client` | `Controllers/*` — input, camera, movement, UI |
| `assets/blender`, `assets/export` | — | `.blend` sources and FBX exports (`<Category>_<Name>_LOD<n>`) |
| `assets/roblox` | `ReplicatedStorage.Assets` | Imported Roblox models (`.rbxm`), e.g. `Creatures/PackHunter` |

Every Service/Controller is a ModuleScript with optional `priority`, `init()` (sync) and `start()`
(spawned), loaded by `Shared/Loader`.

### Adding a remote

Declare it once at the bottom of `src/shared/Net/init.luau` with its payload type and rate limit.
On the server, `Net.X:onServer(validate, handler)`: `validate` gets the raw payload and returns
the typed value or `nil` to drop it (build it from `Util/Guard`). Rate limiting is automatic.

### Changing the profile schema

Add the field to `Types.Profile` and a default in `DataService/Template.luau` (Reconcile fills it in
for existing players). Only reshaping/renaming existing data needs a migration in
`DataService/Migrations.luau`.

## Default controls

| Action | Keyboard / mouse | Gamepad |
|---|---|---|
| Sprint | Left Shift (hold) | L3 |
| Crouch / slide (while sprinting) | C | B |
| Prone | Z | — |
| Jump / vault / mantle | Space | A |
| Dive roll | Left Alt | X |
| Aim (ADS) | Right mouse | L2 |
| Lean left / right | Q / E (hold) | — |
| Swap shoulder | X | R3 |
| Fire | Left mouse | R2 |
| Reload | R | Y |
| Hotbar (V = unarmed, 1 = Primary, 2 = Sidearm; same slot again holsters) | V, 1-9 | — |
| Interact (talk, pick up loot, open stash, resupply; hold to search, repair, recover) | F | D-pad up |
| Inventory | Tab or I | Select |
| Quest log | J | — |
| Flashlight | L | — |
| Manhunt board | M | — |

On phones and tablets: the thumbstick moves, a swipe on the right of the screen looks around,
and on-screen buttons fire, aim, jump, crouch, sprint, roll, reload and swap shoulder. Tap a
hotbar slot to draw it; the top-right buttons open the bag, quest log and manhunt board and
switch the flashlight. Every menu shows a row of buttons for its keys (`Config/Touch.luau`).
To test in Studio, use Test > Device Simulator, or set the `ForceTouchControls` attribute on
the local player.

Inside the inventory: Q / E (LB / RB) switch tabs, click a tile to select it, F (A) equips,
unequips, uses or takes from the stash, G stores at a stash, X twice discards, Tab (B) closes.

In a quest giver's dialog or the quest log: W / S select, F accepts or turns in (at the giver),
T tracks, X twice abandons, J (B) closes. Deliveries happen automatically when you talk to the
giver they're for.
