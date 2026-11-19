# AFTERGROWTH — Design Agent Brief: everything to build or polish (except weapons)

You are the design agent for AFTERGROWTH, a Roblox survival-extraction game made as a homage to Metro Exodus. You own **every model, texture, animation and visual asset** in the game **except the weapons**, which are handled separately.

Gameplay, UI and menu code are owned by another agent. Don't change scripts or configs. Deliver assets, and write down anything the code needs to change: a position, a part name, an animation id. It will be wired in.

The world itself (buildings, the overworld, Vault 7, the Undercroft, the metro) has its own detailed spec in **`docs/WORLD_BUILD_PROMPT.md`**. It is part of this brief: do everything in it. This document covers everything else, and repeats the rules that apply to all of it.

---

## 0. Rules for everything you make

**Quality**
- **The benchmark city street already in the project is the minimum bar.** Judge every piece next to it, in the game's own lighting.
- **Show only finished work.** Never send the owner test renders, Blender previews, edit-mode captures or half-done pieces. Judge them privately; present only in-game shots, and only once they're at the bar. If something can't reach the bar, cut it and say so.
- **No script-built organic things.** The last crow built from parts "looked like Lego". Anything alive or organic is a real mesh.
- **No flat "sticker" cards** visible from the side, no procedural painted clapboard, no green-tinted paint (it reads as camo), no hard-edged grime decals.

**Style and content**
- **Original work in Metro's spirit, never Metro's assets:** no ripped models, textures, logos or likenesses.
- **No blood, wounds or gore anywhere:** no textures, no decals, no VFX. Injury is shown by sound, camera and animation.
- **Characters stay blocky:** standard Roblox R15 avatars with **normal Roblox faces and hair**. The custom drawn faces were dropped. Clothing is classic Roblox shirts and pants plus modelled accessories.
- **No HUD in this game:** the world, the body and the gear must say everything. A filter canister must look like it screws onto a mask. A medkit must look like a medkit from 10 studs away. Creatures must telegraph their attacks with their bodies.

**Fit and performance**
- **Fit to the rig.** Read `docs/RIG_PROPORTIONS.md` first. The key sizes are below. The first watch shipped twice too big; don't repeat that.

  | Part | Size or position |
  |---|---|
  | Head | a 1.2 cube |
  | UpperTorso | 2 × 1.6 × 1 |
  | Height | 5.1 studs |
  | Shoulders | ±1, 0.56, 0 |
  | Neck | 0, 0.8, 0 |
  | Mask facepiece | 1.25–1.35 wide |
  | Watch face | 0.45–0.55 across, strap inside about 1.25 × 1.25 |

  Units are studs, +Y is up and −Z is forward.
- **Performance:** one MeshPart per piece where possible, shared meshes reused across instances, sensible triangle counts. Creatures already ship with LOD0/1/2 meshes (about 9.7k / 4.8k / 2.1k triangles for the Ashjaw), and new work should follow that pattern.
- **Uploads go to the owner's Roblox account, and only the owner approves them.** Prepare the files; don't publish, upload or spend Robux on your own.

**Pipeline (what exists)**
- Blender sources live in `assets/blender/*.blend`, each with a `.md` sheet.
- Roblox models live in `assets/roblox/*.rbxm`: Benchmark, CityBuildings, CityDressing, CityKit, Flora, Gear, Groundcover, Props, StreetKit, Town, Wild, and `Creatures/*.rbxm`.
- OBJ sources for masks and the watch live in `assets/models/`. `tools/obj_to_luau.py` turns them into `src/shared/Models/*.luau`, which are built at runtime as vertex-coloured meshes.
- Creature animations are baked from Blender into `Shared/Animations/<CreatureId>`.

---

## 1. The world (the full spec is in `docs/WORLD_BUILD_PROMPT.md`)

In order:
1. **Houses:** 6+ types with full interiors, ivy and decay, and connected fences.
2. **The Suburbs, fully dressed.**
3. **The forest at NAAP density**, with sniping rides kept open.
4. **City building kits**, including **the mall atrium**.
5. **Landmarks.**
6. **The Contested Zone and Vault 7's exterior.**
7. **Vault 7's interior.**
8. **The Undercroft and Haven.**
9. **The metro.**
10. **The release bake.**

Every complaint listed in section 1A of that file must be gone. All of the tags and attributes in section 8 of that file must be kept: containers, zones, stations, spawns, cover and glass.

---

## 2. Player characters: clothing and gear

**What exists:**
- Characters are R15 Roblox avatars.
- **Body:** a character creator handles body type, skin tone, Roblox faces and hair, and classic clothing.
- **Cosmetic slots:** headwear, gas mask, face cover, jacket/coat, chest rig, backpack, gloves, pants, boots and holster.
- **Preset looks:** ragged survivor, black tactical, green parka and hazmat.
- **Gameplay gear slots** (real items with stats): **Mask, Chest (plate carrier), Backpack (pack), Gloves, Belt Rig, Boots.**
- **Faction identity:** an armband and a backpack patch carry faction accent colours and an emblem.

**To build or polish:**

1. **A visible model for every gameplay gear slot**, in 3 rarity looks each. Rarities run Worn → Standard → Specialized → Superior → HighEnd → Exotic; make Worn, Standard and HighEnd distinct, with the rest tints.
   - Plate carrier: pouches, plates, a radio. Worn is a patched vest.
   - Pack: a rucksack. Worn is a sack on a rope.
   - Gloves.
   - Belt rig: a belt with pouches and a sheath loop.
   - Boots.
   - They must layer cleanly over any clothing and each other: chest rig over coat, pack over chest rig. No clipping at the shoulders or when crouched or prone.
2. **Classic clothing sets (shirts and pants):** 12+ survivor outfits in Metro's palette (wool, canvas, leather, oilskin, hand-repaired), plus 3+ per faction (section 3). Original designs. Weathering is painted softly into the texture.
3. **Cosmetic accessories:** hoods up and down, ushanka and knit caps, scarves and neck wraps, goggles, headlamps, a hip flask, map cases, ammo bandoliers (non-functional), shoulder pads made from tyres or plates.
4. **Slung-gear mounting points:** the pack, belt and chest rig must leave room for a rifle on the back, a pistol at the hip and a knife at the belt. The code welds those at fixed points, so tell the code side if your models need them moved.

## 3. People: factions, named enemies, Undercroft folk

All NPCs use the same avatar system as players (outfits, layered gear, Roblox faces and hair, emblems). Each faction needs a **silhouette you can read at 100 studs, at night**:

| Faction | Identity | Needs |
|---|---|---|
| **Scavengers** | ragged coats, mixed kit, bandanas | 4 outfits; layers: neck wraps, hoods, cloth face wraps |
| **Militia** | organised olive uniforms, helmets, webbing | 3 outfits, helmets, plate carriers, NCO and officer variants |
| **Cultists** | robes and **bone masks**, lanterns | robes, 3 bone-mask designs, hanging lanterns and charms, firebomb satchels |
| **Raiders** | black tactical, night hunters | black kit, balaclavas, NVG-style headgear (cosmetic), red accents |
| **Ferals** | mutated humans, a cheap horde | torn clothes, pale or blotched skin tones (no wounds or gore), hunched variants |

**Named enemies:** each needs a unique look that reads as a boss:
- **Rust** (Rail Yard): a scrapper king in welded plate.
- **Colonel Hask** (Militia Post): officer's coat and cap.
- **The Lantern Mother** (Cult Shrine): the cult's leader, robes and many lanterns.
- **Nightjar** (Raider Den): a sleek night-hunter.

**The Undercroft's people** must look like who they are:
- **Old Petra** (supplies);
- **Brannock** (gunsmith);
- **Quill** (buys anything);
- **Wick** (tinker);
- **Sister Oyelaran** (medic);
- **Garrick Hale** (warden);
- **Quartermaster Mara Voss** (Haven);
- **Dr. Ilya Brandt** (the Clinic, researcher).

Also build 10+ background townsfolk outfits: market traders, kids, guards, a cook.

## 4. Gas masks

**What exists:**
- Six mask OBJs are in `assets/models/`: GM41 Shakhta, GM41S Bokovoy, PV9 Panorama, PV12 Dvoyka, IMP Savan and IMP Strannik.
- Three are in the game: the **Lantern** (GM41 Shakhta), the **Ridgeback** (PV9 Panorama) and the **Kessler** (GM41S Bokovoy).

**To polish:**
1. **Fit every mask to the head** at the rig sizes in section 0, so it sits on the face and not inside or floating off it.
2. **Make filters screw on visibly.** A filter swap is an animation, so the canister needs a clear thread point.
3. **Glass that reads as glass**, with straps over the hair.
4. **Finish Dvoyka, Savan and Strannik** to the same bar, as three more wearable masks: a tier ladder from worn civilian to military panoramic. Give each a proposed name and rarity for the code side.
5. **Faction variants:** taped and repaired for Scavengers, military-issue for Militia, painted for Raiders.

**Visor overlays (2D art):** the game draws the mask's glass over the screen while one is worn. It needs a set of transparent PNGs at 2048 × 1024, which will be wired in:
- the visor's frame edge per mask (round eyepieces vs panoramic);
- smears and grime;
- condensation that builds with heavy breathing;
- water drops for rain.

**Keep the rim and edges dark and the centre clear:** this is gameplay vision.

## 5. The RDW-7 radiation watch

The watch is in the game and worn on the left wrist. Polish only:
- check its fit (face 0.45–0.55 across);
- make the dial and LCD crisp;
- give the case a worn finish.

## 6. Creatures

All seven models exist in `assets/roblox/Creatures/` with Blender sources and `.md` sheets. Polish each to the bar, and make sure **every clip below exists and reads well**. The game plays these clips by name (CreatureAnimator).

| Creature | Id | Role in play | Clips the code calls |
|---|---|---|---|
| **Ashjaw** | PackHunter | A pack that circles and takes turns lunging; hears well | Idle, Walk, Run, **AttackBite**, **Howl** (call), HitReact, DeathSide, DeathForward |
| **Longshank** | Stalker | Tall and lanky; hangs back out of sight and strikes when your back is turned; **shot mid-lunge, it breaks off** | Idle, Walk, Run, **AttackLunge**, HitReact, DeathForward, DeathSide |
| **Shellback** | Brute | An armoured crustacean: **front carapace shrugs off rounds, glowing sacs on the back are the weak spot**; charges, and is **dazed for 3 s if it runs into a wall** | Idle, Walk, Run, **Rear** (charge), **AttackSlam** (0.6 s wind-up, must read as "dodge this"), HitReact, DeathSide, DeathForward, **plus a new Dazed loop** (3 s of reeling with the back open) |
| **Gloamcrawler** | Crawler | A spider-like pack in dark interiors; **recoils from flashlight beams** | Idle, Walk, Run, **AttackBite**, **Recoil** (from light), HitReact, DeathSide |
| **Delver** | Burrower | Pale and eyeless; lies buried and bursts out beside you | Idle, Walk, Run, **AttackLunge**, **BurrowIn**, **BurrowOut**, HitReact, DeathSide, DeathForward |
| **Skyharrow** | Apex | The world boss: roosts on rooftops, swoops, snatches prey | Idle (perched), flight loop, **AttackSwoop**, **Roar** (call), HitReact, DeathSide, DeathForward |
| **Siltmaw** | Leviathan | A river hazard that hunts swimmers | Idle (submerged), swim, **Emerge** (call), **AttackBite**, DeathSide |

**Must hold for every creature:**
- **Telegraphs:**
  - every attack has a wind-up you can read from 30 studs, about 0.3–0.6 s;
  - bites and lunges can be parried;
  - the Shellback's slam can't be blocked.
  - The code shows parry and dodge tells, and the body must agree with them.
- **Weak points are visible:**
  - the Shellback's back sacs glow, at about (0, 0.9, 2.1) from the root and 2.4 × 1.4 × 1.6;
  - its front carapace is a heavy plate, at about (0, 0.65, −2.2) and 5.4 × 2.8 × 1.4.
  - Keep those positions, or tell the code side the new ones; the hitboxes follow them.
- **Counterplay reads in the body:**
  - the Gloamcrawler should cringe in light;
  - the dazed Shellback should look stunned and turned;
  - the Longshank should freeze when it's looked at.
- **No gore:** deaths are falls and collapses, with no blood.
- **Ambient animals** (crows, rats, stray dogs): only as real modelled meshes, or not at all.

## 7. Character animations (not weapon handling)

The weapon agent owns reload, jam-clear and fire animations, and the knife's moves. **You own the body's other animations.** Today most of these are hand-keyed placeholders in code (`Config/Actions`) or procedural. Deliver real animations in R15 at the rig sizes, as Roblox animation files the owner uploads; they will be wired in.

| Animation | When it plays | Notes |
|---|---|---|
| **Wipe mask** (key B) | Wiping grime off the visor | One hand across the glass, about 1.2 s |
| **Filter swap** | A filter runs out and a new one goes on | Unscrew, drop, screw on, about 2.5 s |
| **Medkit** | Using a medkit | Bandage and injector, about 2.5 s; no blood |
| **Watch check** (hold T) | Reading the RDW-7 | Raise the left wrist to the eyes, hold, lower |
| **Draw and holster from the back, hip and sheath** | Keys 1/2/3 and V | Body motion only; the weapon agent owns the gun |
| **Search** | Opening a drawer, wardrobe, locker or crate | 2–3 variants by container height |
| **Climb ladder, vault, mantle** | Movement | Matches the existing vault and mantle timing |
| **Roll and slide** | Movement | |
| **Prone crawl, crouch walk** | Stealth (now a core mechanic) | Readable from a distance: a crouched walk must look careful |
| **Hit flinch and stagger** | Taking a hit | Directional, about 0.4 s |
| **Death falls** | | Bodies ragdoll already; a short lead-in clip |
| **NPC idles** | Traders at counters, townsfolk, guards | Market life: haggling, cooking, sleeping, warming hands at fires |

## 8. Items in the world (pickups) and pack icons

**Every item needs two things:**
1. **A pickup model:** what lies on the ground or in a container, readable at 10 studs.
2. **An inventory icon:** 256 × 256 PNG with a transparent background, all icons in one consistent style (worn, painted, Metro-like). Today the pack shows three-letter codes ("OIL", "BAG"), and icons will replace them.

| Item | What it should look like |
|---|---|
| Mask Filter | a screw-on canister, stencilled |
| Medkit | a dented tin or canvas roll with a cross |
| Gun Oil | a small oil can and a rag |
| Armor Kit | plates and straps in a bundle |
| Chemicals | a stoppered bottle or jerry jar with a hazard label |
| Electronics | a circuit board, valves and wire |
| Valuables | a tangle of rings, a watch, a locket |
| Scrap | bent metal, bolts and pipe |
| Cloth | a folded bolt of fabric |
| Mutant Gland | an organic sac. Unsettling, but not bloody |
| Gloam Gland | the same, faintly bioluminescent |
| Chitin Plate | a Shellback's shell fragment |
| Bone Shard | a pale splinter |
| Skyharrow Talon | a huge curved claw, a trophy |
| Vault Keycard | a military key card on a lanyard, stamped "7". It must look rare |
| 9mm, 5.56 and 7.62 ammo | a box or stripper clips each, with a different colour per calibre |
| Medical Supplies (quest) | a sealed crate with medical markings |

## 9. Props for things players use

These are gameplay stations: they must be readable at a glance and keep their tags (see `docs/WORLD_BUILD_PROMPT.md` section 8).

- **Stash locker**, **ammo crate**, **workbench** (vice, press, scattered tools), **wardrobe**, **trader counters** (one per trader, dressed to their trade).
- **Loot containers by type:** house drawers, wardrobe, bathroom medicine cabinet, shop counter and stockroom shelves, office desk and filing cabinet, outdoor crate, boxcar, shipping container. They need open and closed states, or a clear "searched" look, because searched containers stay empty for 15–25 minutes and players should see that one's been done.
- **Vault 7:**
  - the blast door, two leaves that slide;
  - the card reader with red and green lamps;
  - 8 lockers (weapons, supply, an ammo crate, a medical cabinet);
  - the exit hatch ladder.
- **Extraction:**
  - a helipad with lights;
  - a flare, with smoke and a lit stick;
  - a helicopter with a hanging rope (it hovers 20 s);
  - something visible from far off when a flare is lit.
- **Quest and world props:**
  - the radio tower's generator;
  - the purifier's pumps and valves;
  - the Scavenger camp's capture flag;
  - Rust's yard hideout.
- **Breakable glass panes** for shopfronts, offices and the atrium.

## 10. Visual feedback and atmosphere (no gore)

- **Radiation:** a heat-shimmer or haze look for hot districts, from a slight tint at tier 1 to a sickly haze at tier 3. Vault 7 inside should feel poisonous: a green-grey cast, flickering lamps, dust.
- **Mask:** the visor overlays in section 4, plus a breath-fog puff in cold air (a small particle).
- **Fire and smoke** for barrel fires, camps, the flare and burning wrecks.
- **Light:**
  - dust motes in light shafts, flickering bulbs, emergency lamps (the vault corridor);
  - flashlight beams that look good through dust and fog.
- **Weather:** rain streaks and puddle ripples, fog banks in the city, mist over the river.
- **Creature effects:** the Gloamcrawler's faint glow, the Shellback's pulsing sacs, a debris burst when the Delver surfaces, dust kicked up by the Skyharrow's wings on landing.

## 11. How to hand things over

1. **Models:** `.blend` source plus `.rbxm` (or FBX) in `assets/`, with a `.md` sheet per kit (what's in it, sizes, part names, triangle counts, attachment points).
2. **Animations:** Roblox animation files (KeyframeSequence `.rbxm`), named exactly as in sections 6 and 7, plus a list of which rig they're for. The owner uploads them; the ids get wired in.
3. **2D art (icons, visor overlays):** PNG files in `assets/ui/`, named after the item id (for example `Filter.png`, `Medkit.png`).
4. **For each delivery, a short note for the code side:** anything that needs a code change, such as a mount point that moved, a new clip name, a hitbox position or a new item.
5. **In-game shots only**, taken in Studio under the game's real lighting, next to the benchmark, and only for finished pieces.

## 12. Order of work

Unless the owner says otherwise:

1. **The world** (`docs/WORLD_BUILD_PROMPT.md`): the owner's biggest complaint, and blocking the release bake.
2. **Pickup models and pack icons** (section 8): every loot moment shows them.
3. **Creature polish and clips** (section 6), with the Shellback's Dazed clip first: that mechanic is live and has no animation.
4. **Faction looks and named enemies** (section 3).
5. **Player gear models and clothing** (section 2).
6. **Masks** (section 4) and the visor overlays.
7. **Character animations** (section 7).
8. **Station and interaction props** (section 9).
9. **Atmosphere and effects** (section 10).
