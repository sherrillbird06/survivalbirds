# World split: one game, four places (design)

Owner's decisions 2026-11-27: "2" (hub and gates), "sounds fine to me" (the shape below), "1"
(after a death you wake at the area's own shelter). Builder's calls are marked as such.

## Why

The live test (release22, 0.13.0) can't be joined: error 279 on console, "The server has shut
down" on PC. The baked world is 1.29 million instances (859,474 parts); a server-only copy of
the release measured 6.2 GB before anyone joined (Stats:GetTotalMemoryUsageMb in a local
StartServer, 2026-11-27). Roblox gives a game server about 6 GB, so the server dies as soon as a
player arrives. Release 21 had the same map and was never joined live.

Where the instances are: Suburbs 465k (1,977 furnished houses = 355k), the wild forest 227k,
Downtown 175k, street fill 134k, Contested 124k, Hospital 72k, Financial 33k, Industrial 26k,
everything else under 11k each.

## What we're building

The surface splits into three area places plus a hub place, all in the existing "Aftergrowth
test" game (universe 10774291668), sharing one save (ProfileStore keys are per universe).

| Place | Holds | Gates (ways down to the hub) |
|---|---|---|
| **Undercroft** (root place, 108937878322735) | the hub: traders, jobs, stash, wardrobe, trading, the train platform | — |
| **North** | Ridge + the wild forest, Reservoir, Financial, Rail Yard | Uptown station; new hatches at the Rail Yard and by the Radio Tower |
| **Suburbs** | Suburbs | Haven station; the Haven hatch |
| **South-east** | Downtown, Hospital, Contested Zone (+ Vault 7, both extraction pads), Industrial, Port | Central, Eastside and Medical stations |

**Travel (hub and gates).** In the Undercroft you board the train at the platform: each player
picks an area (and station) on the platform's board; that area's train leaves on a short
countdown and takes everyone who picked it, together, to the same server (builder's call). No
new train model for now: the existing platform and dead train car, the board, a countdown and a
teleport loading screen; a proper train is a later art task (builder's call). The Undercroft's stairwell still comes out at Haven (Suburbs). In an area, any gate
takes you back down to the Undercroft. There's no walking from one area into another: an
area's outer edge is closed off (terrain, wall or wreckage that reads as the world's edge, not
an invisible wall where avoidable).

**Death (owner: option 1).** You die in an area → you wake at that area's own shelter, in the
same server: Haven in the Suburbs, the Clinic in the South-east, and a new shelter at Uptown
station in the North. Your pack lies where you fell for its 15 minutes
(Expedition.DEATH_DROP_SECONDS), in the server you're still in, so you can go back for it, as
today. The Undercroft is a gate away. (Why: Roblox closes a server once its last player leaves;
waking in the hub would empty a solo player's area server and lose the pack at once.) Combat-log
drops need nothing new: quitting is the penalty.

**Leaving.** Quit on the surface → when you rejoin you're sent straight back to that area at the
spot you left (the logout spot fixed in ceb8279). Quit in the hub → you rejoin in the hub. The
combat-log rule (leaving within 15 s of a fight leaves your pack) applies to quitting only:
**taking a gate or the train is never a combat-log**, and travelling never drops anything.

**Arriving without a travel record** (joining a friend through Roblox, a teleport that half
failed): allowed; you arrive at the area's main station, or at your logout spot if it's in this
area (builder's call). **Going back down:** any Undercroft server; people who take a gate
together stay together (builder's call). **Day and night** run on real-world time so every
place shows the same hour (builder's call). **Releases** restart the servers of all four places,
so nobody is sent from a new build to an old one (builder's call).

**Whole-world systems, per area.** Each area runs only what's inside it: enemy spawns
(Map.SPAWNS), the Skyharrow's roosts (ApexService), named enemies (NamedEnemyService), the
Siltmaw where its river is (LeviathanService), extraction (South-east only), Vault 7
(South-east), zones and safe zones (ZoneService), radiation districts, ground cover. The map
screen shows the area you're in. A quest whose target is in another area points at the nearest
gate down (and in the hub, at the platform).

**Studio.** Studio can't teleport between places. Config/Map gains the area to build in Studio
(like Map.WORLD's DevRange today); in Studio a gate or the train reports where it would send
you and, for testing, rebuilds nothing. Each area has its own baked release file and its own
published place.

## Goals

- Every place's server, idle, measures **at most 3.5 GB** in a local StartServer
  (Stats:GetTotalMemoryUsageMb), leaving room for players, NPCs and drops under the ~6 GB cap.
- A player can join, go up to each area, come back down, die, recover their pack, quit and
  rejoin — on PC and on console — without losing anything.
- Friends who board together arrive together.

## Non-goals

- Making the map itself lighter (fewer houses, client-side plants). Not needed if each area fits;
  it's the fallback if one doesn't (see "Left to the builder").
- Seamless border crossing between areas.
- New content: the areas are today's districts, cut along their existing edges.

## Anti-goals (a failure even if it works)

- Anyone loses a pack, items or progress because of a teleport (failed teleport, session-lock
  race, teleport counted as a leave).
- Teleports that can be triggered or redirected by the client (destination, server, arrival point
  are server-decided).
- A Studio test path that silently differs from live: what Studio can't do (teleports) is shown,
  not faked.

## Constraints

- One universe, existing root place id kept (the root becomes the Undercroft). New places are
  added to the same game.
- Server-authoritative travel: the destination and arrival are written into the profile by the
  server before the teleport and read back by the arriving server; TeleportData from the client
  is never trusted.
- The session lock: the leaving server must release the profile (EndSession) before the
  arriving server can start it; ProfileStore waits/steals. Travel must not use the 5 s
  combat-log hold.
- Teleports fail sometimes (full server, throttling): retry, then tell the player and keep them
  where they are, unharmed.
- Specs for the pure rules (which area holds a position, which gate is nearest, what a rejoin
  does, the travel rules); the impure shell is tested by playing.
- Releases: one baked file and one publish per area place, plus the hub. The project notes'
  release steps are updated.

## Approaches considered

1. **Open borders** — walk over the line, short loading screen, arrive at the same spot in the
   next area. Most like one world; every crossing is a server switch, friends split. Not chosen.
2. **Hub and gates** — the Undercroft and the metro connect everything. **Chosen by the owner**:
   simple and robust, groups travel together, fits the Metro Exodus feel.
3. **Hub plus crossings** — 2 plus marked crossings between neighbouring areas. Not chosen.
(Earlier: lightening the map, or cutting areas for the test — the owner chose the split.)

## Left to the builder

- Exact area edges (along district rects), how each edge is closed off, and how terrain (river,
  sea, reservoir, ridge) is cut so each place builds only its own area's terrain.
- The train/platform UI and the boarding countdown; the teleport loading screen.
- How the gate hatches look (reuse the Haven hatch and station halls).
- Where the hub is built in its own place (it can stay at its coordinates or move to the origin).
- If an area measures over 3.5 GB: lighten that area (plants grown on the client, fewer furnished
  interiors away from sites) until it fits — and say so.
- How the release pipeline names files (e.g. `build/release23_North.rbxl`).
