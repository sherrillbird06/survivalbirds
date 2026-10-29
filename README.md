# AFTERGROWTH (working title)

Open-world PvEvP survival looter-shooter for Roblox, set in an overgrown, collapsed city.
Built with Rojo + Wally, strict Luau everywhere.

## Setup

1. Install [Rokit](https://github.com/rojo-rbx/rokit), then the pinned toolchain: `rokit install`
2. Install packages: `wally install`
3. Live-sync into Studio: `rojo serve`, then connect with the Rojo Studio plugin.
   Or build a place file: `rojo build -o build/aftergrowth-dev.rbxlx` and open it in Studio. Use a new file name each time: Studio saves the open place back over its file when the window closes.

In Studio, if the place has no `Workspace.Map` yet, a movement test range (`DevRange`) is built
automatically when you press Play: traversal obstacles in front of spawn, training dummies behind it, and an AI arena to the east (x 100–200) with a Scavenger squad and a patrol.
West of spawn is a safehouse corner with a stash locker and an ammo crate; supply crates sit by
the safehouse, in the Scavenger camp and near the Ashjaw den.
Quest sites (M5): the Quartermaster at the safehouse's south end, Dr. Brandt's clinic (-85, 90),
the radio tower (-150, 40), the water purifier (60, -130), Rust's rail yard (-165, 165) and the
hospital annex (110, 150). The Scavenger camp doubles as the ScavCamp control point.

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

Inside the inventory: Q / E (LB / RB) switch tabs, click a tile to select it, F (A) equips,
unequips, uses or takes from the stash, G stores at a stash, X twice discards, Tab (B) closes.

In a quest giver's dialog or the quest log: W / S select, F accepts or turns in (at the giver),
T tracks, X twice abandons, J (B) closes. Deliveries happen automatically when you talk to the
giver they're for.
