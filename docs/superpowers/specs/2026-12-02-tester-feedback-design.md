# Tester feedback, round 1 — design

Owner, 2026-12-02, passing on the first testers' complaints: "incorporate these as you see fit based
on level of quickness". The owner opted out of the design conversation, so every choice below is
mine, stated so it can be corrected.

## What the testers said, and why it happens

| Complaint | Cause found |
|---|---|
| Pulling out a weapon gets you stuck | The server welds a freshly built gun model onto the character while the model still sits at the world origin, thousands of studs away. That snap leaves the player-owned character frozen (velocity reads 12, position doesn't change) until the next change to its body. Holstering rebuilds the slung gun, so after putting a gun away you can't move at all until you draw again; drawing stalls briefly too, until the grip is swapped to a motor. Reproduced 2/2, and placing the model at its mount first fixed it 2/2. |
| No enemies to fight | About 58 spawn points across a 14 km map; each fills only within 650 studs of a player, and in safer districts 45% of the time it stays empty for 8-15 minutes. Long walks meet nothing. |
| You start in a highly radiated area | The whole surface is irradiated (owner's call of 2026-11-16) and the North's main station and shelter stand in the Financial Ruins, a tier-3 district. |
| Most of the map shouldn't be radiated; going into radiation should pay better; filters should drop more; guns should be in radiated zones | Radiation and loot both follow the district tier, but every district is irradiated and loot quality barely changes. Filters are about a tenth of a generic container's odds and absent from creatures. |
| Your body stays on the ground instead of your pack | A dead player's items scatter as separate ground pickups and a copy of the body lies there for 90 s. |
| Craft makeshift weapons until you find real ones | Crafting makes only stacks (filters, medkits, ammo). |

## Goals

- Drawing and holstering never stop you moving.
- Something to fight within a few minutes of walking anywhere outside a shelter.
- About a third of the surface is clean air, with a clean district in every area; the air gets worse
  in steps, and the worse the air the better the loot, the more guns and the more filters.
- Dying leaves your pack where you fell, holding everything you lost, and no body.
- A crafted gun early on that is clearly worse than a found one.

## Non-goals

- No new 3D models: the death pack is the real rucksack, the makeshift guns reuse the P9 and R-4
  models (as the Ashbreaker already does). Show only finished work.
- No change to how masks and filters work in irradiated air.
- No HUD (owner's direction): the board only gains a word per stop about its air.

## Decisions (mine)

1. **Weapon freeze.** Every weapon model is placed where it will sit before it's joined to a body:
   the slung gun at its mount, the drawn gun at the hand's grip before `EquipTool`
   (`WeaponModel.sling`, `WeaponModel.placeInHand`). NPC draws go the same way.
2. **Radiation by district** (`Config/Radiation.DISTRICT_LEVEL`), replacing "tier is the air":
   - 0 clean: Suburbs, Hospital, Ridge (37% of the surface; one in every area)
   - 1 light: Reservoir, Rail Yard, Downtown, Port
   - 2 hot: Financial, Industrial
   - 3 deadly: Contested; 4 inside Vault 7 (unchanged)
   The shelters (Safehouse, Clinic, Shelter zones) are clean air too. In clean air the dose falls,
   filters don't burn, and the visor, alarm and breath effects are off — the client reads a new
   `SafeAir` attribute; `CleanAir` keeps meaning "underground" for trading.
3. **Loot by air** (`Config/Loot.LEVELS`, replacing `TIERS`): emptier and plainer in clean air, then
   steadily fuller, higher gear score and rarity, more second finds; hot and deadly air add an extra
   gun roll (12% / 25%); every level adds an extra filter chance (10/20/25/30%). Enemies killed in
   worse air also roll with that air's rarity bias. The generic filter share goes from 10% to 20%.
4. **Encounters** (new `EncounterService`, `Config/Encounters`): every player outside a shelter and
   off the Undercroft gets a group 140-220 studs away once things have been quiet near them for
   75-120 s — scavengers or ferals in clean air, bigger and harder groups (militia, raiders,
   cultists, creature packs) the worse the air. They leave quietly when nobody is near. Plus the
   fixed spawns: quiet chance cut (45/30/10% → 15/10/0%), activation range 650 → 850.
5. **Death pack**: the scatter becomes one pack on the ground (the dead player's own backpack look,
   or the rope sack), "Open <name>'s pack"; opening it spills everything around it as ordinary
   pickups. It lasts the old drop time. The body isn't kept after respawn.
6. **Makeshift guns** at the workbench: a Scrap Pistol (Scrap 6, Chemicals 2) and a Scrap Carbine
   (Scrap 12, Chemicals 4, Electronics 1), always Worn, level 0, at 55% condition so they jam — real
   guns from hot zones are plainly better.
7. **Arrivals**: the board shows each stop's air ("clean air" / "light" / "hot" / "deadly").

## Left to the builder

Exact encounter rosters per level, spot-finding details (ground, not a roof or water), pack pose.

## Approaches considered

- Encounters by baking more spawn points: needs every area rebaked for each tuning pass and still
  spaces fights by geography, not by the player. Rejected for the runtime spawner.
- Radiation off entirely in tier 1 only: just 25% of the map and the North has none. Rejected for the
  per-district table.
- New makeshift weapon models: a modelling and baking job; not quick. Rejected for reused models.
