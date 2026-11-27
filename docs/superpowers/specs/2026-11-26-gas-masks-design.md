# Gas masks rebuilt — design

Approved approach: 2026-11-26 ("Keep my models, baked"). Plan 2 of the wearables work
(`docs/superpowers/specs/2026-11-26-wearables-design.md`, "Gas masks").

## Intent

The owner wants their six gas mask designs kept, but they "don't look good" next to the rebuilt
gear, and they must sit **snug on the head** (owner, 2026-11-26), the same way the RDW-7 watch now
sits tight on the wrist. Everything in the game is meant to read as realistic, in the spirit of
Metro Exodus, and the benchmark street is the quality bar. Performance matters: masks are worn by
nearly every player and many NPCs at once.

Why they look bad today: each mask is the owner's OBJ (9–12k triangles after triangulation, 7–10
materials) converted to a Luau vertex table (`src/shared/Models/Mask_*.luau`) and rebuilt on
**every client for every character** as an EditableMesh with one flat colour per material
(`Util/MeshKit`, `MaskController`). No textures, so rubber, steel, glass and paint all read as
flat plastic; the build can fail when the client's EditableMesh budget is full (a retry was added);
and the mask is a real-head model scaled about 8.5× and pushed onto the blocky head, so some
(the IMP hoods especially) sit inside or float off it.

## Goals

- The six designs, from the owner's OBJs in `assets/models/`: GM-41 Shakhta, GM-41S Bokovoy,
  PV-9 Panorama, PV-12 Dvoyka, IMP Savan, IMP Strannik. Shapes stay the owner's.
- Each mask baked on the existing Blender pipeline (`assets/blender/scripts/weapon_lib.py` style:
  recipe materials, `ROBLOX_GRADE`, 1024 maps: colour, normal, roughness, metalness) so its
  materials read as what they are: rubber, weathered and dark steel, olive-painted filter
  canisters, stencils, repair tape, canvas, wool, cotton, strap rubber.
- **Snug fit:** fitted to the R15 head the game uses (the stock head mesh, about 1.2 studs a
  side): the face piece seats on the head's front with no gap and no sinking; straps and the
  Strannik's balaclava and scarf follow the head's sides, top and back within a hair's width
  (≤ 0.03 studs), never cutting into it or standing off it.
- **Mild squash (owner, 2026-11-26):** the owner's masks are shaped for a real face (taller than
  wide, about 0.16 × 0.25 m); the head is a 1.2-stud cube, so no uniform scale fits. Each face
  piece is scaled to about the face's width (1.05–1.15 studs) and squashed a little in height
  (to about 1.15–1.3 studs, roughly a 1.4 : 1 squash rather than the 2 : 1 a full box fit would
  need), so the design stays recognisable and seats flat on the face. Visors, valves and filter
  canisters keep their own proportions and stick out as they naturally do. Straps and hoods are
  then refitted to the head; they don't follow the face piece's scale.
- **Hooded masks (builder's call, 2026-11-26):** the IMP Savan's and Strannik's hoods become
  close cowls over the head (within about 0.08 studs), with the folds kept shallow and carried
  in the baked maps; the shoulder cape is trimmed to a collar so it doesn't cut through vests,
  packs and coat collars. Hooded masks hide hair.
- **Glass reads as glass:** the lenses are their own small part (Glass material, slight
  transparency and reflectance) rather than a painted colour.
- **The IMP Strannik gets a filter (owner, 2026-11-26):** its OBJ has none (hood, balaclava,
  scarf, goggles and cord only). It gets the GM-41's own canister, the owner's part, mounted at
  the mouth through the balaclava, so it protects like the others and has a filter to swap.
- **Filters screw on visibly:** each canister keeps a clear thread ring where it meets the mask,
  and is its own part (two on the PV-12), baked with the mask's maps, so a future filter-swap
  animation can unscrew it without re-baking (builder's call).
- **Cheap:** one shared model per mask, built once in Blender and uploaded, about 3,000–4,000
  triangles in all: the body, a lens part and the filter canister part(s), worn like the other
  gear (cloned, welded to the head).
  No per-client mesh building any more.
- **All six in the game, chosen by rarity** like the vest, pack, belt, gloves and boots
  (`Config/GearLooks`), from worn civilian to military panoramic (the owner's ladder,
  `docs/DESIGN_AGENT_PROMPT.md` §4):

  | Rarity | Mask | Why there |
  |---|---|---|
  | Worn | GM-41 Shakhta | the common rubber mask; the issued kit's GM-41 |
  | Standard | GM-41S Bokovoy | the same family, side-mounted filter |
  | Specialized | IMP Savan | improvised canvas shroud over a filter mask |
  | Superior | IMP Strannik | the wanderer's rig: hood, balaclava, scarf, lenses |
  | High-End | PV-12 Dvoyka | military, twin filters |
  | Exotic | PV-9 Panorama | military panoramic visor |

  The issued kit's mask (`Gear_Lantern_Mask`, Worn) is therefore the GM-41 Shakhta, as the
  wearables design promises. This replaces today's choice by brand (Lantern / Ridgeback /
  Kessler); brands keep their stats and set bonuses.

## Non-goals

- New mask designs, or the Roblox catalog gas mask (the owner chose to keep theirs).
- Faction paint variants (taped for Scavengers, military for Militia, painted for Raiders): a
  later pass; the rarity ladder already varies what people wear.
- The visor overlay art itself (the 2D frame, grime, condensation PNGs). It keeps working; only
  which frame shows changes (below).
- Changing how masks protect (filters, radiation) — gameplay is untouched.

## Anti-goals

- A mask that floats off the face, sinks into the head, or has straps standing off the head.
- Anything that brings back per-client mesh building or the "mask didn't appear" failure.
- Losing the owner's shapes (no redesign by stealth).
- A mask that looks less realistic than the vest and pack next to it.

## Constraints

- Blender 5.2 headless, as for the gear tiers (`build_gear_tiers.py`, `build_watch.py`); FBX
  imports into Roblox mirror X and come in centimetres (see `scripts/studio/import_gear_tiers.luau`).
- Uploads go through the Studio MCP from the owner's account; never publish to the Marketplace or
  spend Robux.
- Texture budget: 4 maps × 1024 per mask, shared by every wearer.
- R15 blocky head; characters use the stock head mesh (`LoadCharacterAppearance` off).
- Must work for players, NPCs and named enemies (NPCs wear masks through their looks too).

## Approaches considered

1. **Keep the owner's models, baked (chosen).** Import each OBJ into Blender, keep its shape,
   reduce it to the budget, bake its materials to 1024 maps, fit straps and hood to the head.
   Shapes stay exactly the owner's; the work is mostly fitting and baking.
2. Rebuild each mask from scratch in Blender using the OBJ as reference (as the watch was).
   More control over topology and UVs, but it risks drifting from the owner's designs and is
   about twice the work.
3. Use Roblox's catalog gas mask. The owner chose to keep their own designs.

## How it gets made (decided)

- A Blender script (one per the repo's convention, e.g. `assets/blender/scripts/build_masks.py`)
  that for each mask: imports the OBJ, scales it to the head (real metres → studs), places it on a
  head proxy matching the R15 stock head, reduces it to the triangle budget, fits the straps /
  hood / balaclava / scarf to the head surface, separates the lens faces into a lens mesh,
  assigns recipe materials per the OBJ's material names, bakes the 1024 maps, writes previews
  (front 3/4, side, back), and exports FBX for the body and the lens.
- Uploaded and imported like the gear tiers into `ReplicatedStorage.Assets.Gear` (one model per
  mask: the baked body and the glass lens part), saved in `assets/roblox/Gear.rbxm`.
- Worn like the other gear: `Config/GearLooks` gains the Mask slot's styles by rarity;
  `Util/Look` welds the mask to the head. `MaskController`'s per-client building goes; whatever
  still needs a client side (hiding your own mask in first person) keeps working.
- The visor overlay picks its frame per mask: the panoramic frame for the PV-9 and the PV-12
  (its OBJ has a single panoramic visor too), round eyepieces for the GM-41s and the Strannik's
  goggles, and none for the IMP Savan (no glass in its OBJ). (Builder's call.)
- **Layering with the Head and Face slots (builder's call):** while a gas mask is worn, the
  Face-slot pieces that would poke through it (bandana, gaiter, dust mask, knit mask, goggles,
  balaclava) are hidden; they stay worn and their effects still count. Head-slot pieces (hats,
  helmets, hoods) show over the mask's straps.
- **NPCs (builder's call, following the wearables design's "what they wear is what they can
  drop"):** factions wear real Mask items from their `wear` lists at a rarity per faction
  (NpcFactory gains a per-entry or per-faction rarity), replacing today's look-only
  `gasMask = "Respirator"`. Suggested: Scavengers Worn/Standard, Cultists Specialized, Raiders
  Superior, Militia High-End.
- `src/shared/Models/Mask_*.luau` and the mask path in `Util/MeshKit` are retired once nothing
  uses them.

## Left to the builder

- Exact triangle counts within the budget, and the reduction method (decimate vs. manual), as
  long as silhouettes and the filter threads survive.
- Recipe choices per OBJ material, as long as each reads as its material at the benchmark bar.
- How the fit is enforced in Blender (shrinkwrap with offset, lattice, manual), and how "snug"
  is checked (the ≤ 0.03-stud rule above, plus previews and an in-game look).
- Whether hair shows under a mask's straps or the hooded masks hide it (the hooded IMP masks
  should hide hair).
- How the work is split into tasks and verified (specs for any pure mapping, in-game captures of
  every mask front, side and back on a player and an NPC).
- What to show the owner: only finished, in-game-ready results.
