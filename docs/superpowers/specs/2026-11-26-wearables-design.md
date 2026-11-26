# Wearables: everything you wear is found, real and realistic

Design agreed with the owner on 2026-11-26 (brainstorming). Reference: Apocalypse Rising 2's
cosmetics (https://roblox-apocalypse-rising.fandom.com/wiki/Cosmetics_(Apocalypse_Rising_2)), in
AFTERGROWTH's own Metro Exodus look.

## Intent

The owner wants what characters wear to be part of survival, not a dress-up menu: you start with
almost nothing and everything else is found in the world or taken off the dead, the way AR2 does
it. And it must all look like one realistic, Metro-style world. Today it doesn't: characters mix
blocky "Deepwoken" wear-kit pieces, flat painted classic shirts, vertex-coloured gas masks and the
newer realistic baked gear, and the owner called the result horrid. Testers are waiting on a
somewhat finished product, so this is about looking right as much as playing right.

## Goals

- Nothing is picked: every wearable is an item you find, carry, store, trade and can lose.
- Every survivor starts (and respawns) with worn clothes, a GM-41 gas mask, the P9 pistol and a knife.
- Eleven slots: Head, Face, Gas mask, Top, Outerwear, Bottom, Vest, Belt, Pack, Gloves, Boots.
- Clothes do something: armour, radiation resistance, concealment or pockets, scaled by rarity.
- One consistent realistic look for every wearable, built on the gear kit's materials.
- Performs well with a full server: wearables share meshes and maps, clothes are textures.

## Non-goals

- Robux-bought outfits or a store for wearables (the store stays as it is; nothing here sells
  wearables).
- Dyes or recolouring by players. Colour variants exist only as separate found items.
- Roblox layered clothing (WrapLayer).
- Weather or cold mechanics (no warmth stat).

## Anti-goals (would make it a failure even if it works)

- Anything wearable chosen from a menu instead of found.
- A character mixing realistic pieces with blocky or flat-painted ones.
- Clothes that look like Roblox catalog items or cartoon panels.
- Frame drops with many characters on screen because of what they wear.
- A balaclava that can't be worn under a gas mask.

## Constraints

- Characters stay blocky R15 (docs/RIG_PROPORTIONS.md). Faces, skin tone and hair come from the
  player's own Roblox avatar; there is no face, skin or hair picker.
- Roblox maps are at most 1024; every wearable gets 1024 maps (owner: "screw any budget ... as long
  as the game will perform well").
- The realistic pipeline is `assets/blender/scripts/weapon_lib.py` (procedural, wear-aware
  materials baked to one PBR set per piece) with the gear tiers' extra recipes (quilting, knit,
  rope) in `build_gear_tiers.py`.
- Uploads go to the owner's account (Open Cloud, userId 1790650327); never publish without asking.
- Existing systems to build on, not replace: `Config/Items` + `ItemRoll` (rarity rolls),
  `InventoryService` (slots, equip, stash, weight), `GearStats` (stats), `Config/Stealth`
  (detection), the radiation dose (`RadiationService`), `AppearanceService` + `Util/Look` +
  `Config/GearLooks` (what's equipped decides what's drawn), `LootTables`, `NpcFactory`
  (faction looks), `PvpService` death settlement, `DataService` migrations.

## Approaches considered

- **A. Realistic textures plus 3D where it counts (picked).** Tops and bottoms are classic Shirt and
  Pants textures, but baked from garments modelled in 3D with the gear's materials
  (`assets/clothing/bake_clothing.py`, proven end to end on 2026-11-26). Hats, face pieces, gas
  masks, vests, belts, packs, gloves, boots and bulky outerwear (padded coats, ponchos, ghillie,
  hazmat) are rigid baked 3D pieces per body part; the blocky body never bends, so rigid shells
  read right. Cheapest to draw; one material language.
- **B. Everything in 3D.** Strongest silhouette, but 10-15 extra parts per character for clothes
  alone and every layer must be fitted against every other. Rejected for performance.
- **C. Roblox layered clothing.** Deforming cloth that stacks itself, but awkward on blocky bodies,
  the most expensive per character, and NPCs would pay it too. Rejected.

The owner picked A.

## What was decided

### Items and slots

- Every wearable is an item template in `Config/Items` with a slot, weight, rarity and effects.
  Rarities are the existing six (Worn, Standard, Specialized, Superior, HighEnd, Exotic).
- Eleven slots: Head, Face, Gas mask, Top, Outerwear, Bottom, Vest, Belt, Pack, Gloves, Boots.
  Face (balaclava, bandana, goggles, scarf) and Gas mask are separate, so both can be worn at once.
  Outerwear (coats, ponchos, robes, padded jackets) layers over the Top, so a found shirt goes
  under a found coat (owner agreed, 2026-11-26).
- One-piece items fill several slots at once (owner agreed): a hazmat suit, a ghillie suit,
  coveralls, a cult robe. Builder's call on which slots each fills (e.g. coveralls Top + Bottom,
  ghillie Outerwear + Bottom + Head).
- The brief's extra accessories fold into existing slots (builder's call): bandoliers into Vest,
  hip flasks and map cases into Belt, tyre or plate shoulder pads into Outerwear.
- Today's gear slots map in: Mask → Gas mask, Chest → Vest, Backpack → Pack, Holster (Belt Rig) →
  Belt, Gloves and Boots stay. The gear-by-rarity looks already built (patched vest, chest rig,
  plate carrier, rope sack, rucksack, frame pack, three belts, three gloves, three boots) become
  those items' looks.
- Colour variants are separate items (e.g. Beanie Black, Beanie Olive), found separately.
- Tags in the inventory and on pickups: NEW (never found before), RARE, EVENT, as AR2 shows them.

### Gear rules stay (builder's call, from the owner's "the rarities and everything else is fine")

- The gear slots (Gas mask, Vest, Belt, Pack, Gloves, Boots) keep today's rules: rarity rolled on
  each drop, gear score, brands and set bonuses, talents, and their current stats. Their looks come
  from the rolled rarity (`Config/GearLooks`).
- Clothing (Head, Face, Top, Bottom) also rolls its rarity on each drop (same six tiers, same
  rarity weights), and rolls its effect sizes from it. It has no brands, set bonuses or talents.

### Effects

- Each piece of clothing has zero, one or two effects from: armour, radiation resistance
  (slows the dose), concealment (enemies notice you later, through the stealth rules), pockets
  (carry weight). Magnitude scales with rarity like gear stats.
- Heavy protective pieces weigh more, so protection costs carry capacity.
- Armour from clothing adds to the existing single armour pool (it soaks damage first and Armor
  Kits refill it), not to a hit location (builder's call: location armour would mean reworking the
  damage path, creature bites and blasts have no hit location, and NPCs never headshot players).
- Starting clothes have no effect.

### Finding and losing

- Every respawn (and a new survivor) gets the starter kit: worn shirt and trousers (no effects), a
  GM-41 gas mask with a filter, the P9 and a knife (owner agreed, 2026-11-26). Kit items are marked
  issued: they can't be looted off your body, sold, traded or stashed, and they vanish when you
  die, so respawning never feeds free kit into the economy. The kit replaces today's free respawn
  mask and filter (`Config/Radiation` RESPAWN_MASK) and the free pistol dole (`Config/Expedition`
  DOLE). Old Petra keeps selling masks.
- Wearables come from containers (by place: wardrobes and dressers clothes, lockers and military
  crates military kit, hospitals hazmat), from named enemies' outfits, and sometimes off any enemy
  you kill: enemies drop pieces of what they are wearing.
- On death on the surface you drop everything you carry and wear; your body holds it for anyone,
  you included, to loot. The stash is the only safe place. (PvpService already drops everything
  carried and worn except the knife; worn clothing now joins that.)

### The customizer

- No wearable picks. Your face, skin tone and hair come from your Roblox avatar. The wardrobe
  stations and the creator become a dressing screen for what you own: put on, take off, swap from
  your stash.

### Looks

- How clothes are designed (shape, construction, layering, proportion) follows the owner's
  clothing brief, docs/CLOTHING_DIRECTION.md: Deepwoken-style garment construction adapted to
  this world, one clear primary garment per outfit, stylised proportions, purposeful layers,
  shape over surface noise, per-faction identity (Scavengers, ex-military, cultists). It applies
  when the clothing work starts; it means more of each outfit is real 3D garment (coats, collars,
  structured shoulders, vests) than a plain textures-first approach would give.
- Clothes (Top, Bottom): baked from 3D garments with the gear materials. Builder's call: first try
  them as full PBR maps (1024 colour, normal, roughness) on the body parts themselves, a
  SurfaceAppearance cloned onto each R15 body part in the classic template's UV layout, with
  AlphaMode Overlay so skin tone shows where there's no cloth. If that spike fails in Studio, fall
  back to classic 585 x 559 Shirt and Pants textures (colour only), which the baker already
  writes. The owner hasn't seen either next to the gear yet; show them only once it's at the bar.
- Everything else: rigid baked 3D pieces, one mesh per body part, 1024 maps, shared by every
  wearer; looks follow what is equipped (`Config/GearLooks`).
- Gas masks: the six existing designs (GM-41 Shakhta, GM-41S Bokovoy, PV-9 Panorama, PV-12 Dvoyka,
  IMP Savan, IMP Strannik) rebuilt on the baked pipeline with 1024 maps and fitted to the head,
  replacing the runtime vertex-coloured meshes. The visor overlay picks the frame per mask.
- The RDW-7 watch is already rebuilt (snug strap, 0.5 face) and stays on every character.
- The old wear kit (`build_wear.py`) and the painted wardrobe (`assets/clothing/build_clothing.py`)
  are retired once replacements exist.

### NPCs

- NPC factions and named enemies are dressed from the same wearable items, so what they wear is
  what they can drop.

## Left to the builder

- The exact item list and how many ship first. Aim for AR2's breadth over time; the first
  release needs enough per slot that searching feels rewarding (suggested: 6-10 tops and bottoms,
  10-15 head pieces, 6-8 face pieces, the six masks, plus the gear tiers).
- Effect magnitudes and which items carry which effects.
- Loot table weights and which containers hold which wearables.
- The data migration for existing profiles (map old gear slots, drop saved cosmetic looks, grant
  the starting kit to anyone without it).
- How bodies and dropped items persist and despawn after a death (reuse the drop system).
- Order of work, as long as nothing half-done is shown to the owner.
