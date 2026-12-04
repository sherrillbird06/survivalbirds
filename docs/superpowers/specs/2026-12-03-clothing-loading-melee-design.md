# Realistic clothing textures, loading screens, makeshift melee — design

Owner, 2026-12-03: "I don't want 3D clothing, I just want the current clothes to actually look
similar in quality to my references", plus loading screens with hints, plus makeshift melee
weapons that have "proper animations and a proper holster". Approved as summarised to the owner the
same day. The owner's references for quality are read as the realistic Metro Exodus look the gear
already has (consistent-gear-style); the clothing brief (docs/CLOTHING_DIRECTION.md) still guides
construction (collars, seams, layering, one main garment), painted into the textures.

## 1. Clothing: same flat clothes, realistic quality

**Today.** Tops, outerwear and trousers are drawn on the blocky body as classic Shirt/Pants textures
or painted panels; the WIP baker (assets/clothing/bake_clothing.py) bakes 3D-modelled garments into
the classic 585 x 559 template, but that template gives a torso face 128 px and colour only, so the
result is low-detail and flat next to the gear's 1024 PBR maps.

**Decision (mine, within the owner's "no 3D clothing").** Clothes stay flat on the body parts. Each
garment becomes a full PBR set (colour, normal, roughness) laid out in the blocky R15 body meshes' own UV
layout (Roblox's body composite: one atlas for the torso, one per arm, one per leg) at 1024, worn as a SurfaceAppearance on the body parts it covers (AlphaMode Overlay so
skin shows where there's no cloth). The normal map carries the garment's construction (quilting,
seams, pockets, collars, folds) so it lights like the gear. Fallback if the body parts won't take it:
the same bake written as the classic template. The coats' existing hanging flaps stay as they are
shaped but take the same baked cloth.

- Every item's look keeps its slot and the body parts it covers: a top covers the upper torso and
  arms, trousers the lower torso and legs, a long coat the upper and lower torso and arms.
- The baker is extended: 1024-wide output, normal and roughness passes from the same garment model,
  the gear's materials, the darker Metro grade; garments designed by the clothing brief.
- Order: the pipeline and a spike on one garment (judged in game against the gear); then the starter
  clothes and each faction's signature garment; then the rest of the 29 items. Shown to the owner
  only at the bar.

## 2. Loading screens with hints

- On joining a place (any of the four) and on every trip between areas: one full-screen,
  Metro-styled screen (the menu's look) with the place's name, a progress bar from the client's asset
  preload, and a hint that changes every few seconds.
- Hints live in one config list (radiation and filters, clean air at stations, loot in hot zones,
  your pack on death, crafting makeshift weapons, encounters, the board, gun upkeep, etc.).
- The trip's teleport screen (TeleportService) is the same screen, so leaving and arriving read as
  one load.

## 3. Makeshift melee weapons

- Scrap Machete (one-handed, hip sheath on the left) and Pipe Club (one-handed, per the owner 2026-12-04; carried through a
  loop on the back), workbench recipes, crafted at Worn like the scrap guns.
- Each its own weapon def, model (weapon_lib kit, same style as the scrap guns), its own swing set
  (four-hit combo and a heavy blow, keyed for its weight and grip), draw and holster animations, and
  a visible holster on the body (slung mount) it's drawn from and returned to.

## Approaches considered

- 3D garment shells (the first proposal): rejected by the owner.
- Better painting in the classic template only: cheapest, but 128 px a torso face and no lighting;
  can't reach the gear's quality. Kept as the fallback.
- Roblox layered clothing: rejected before (cost on blocky rigs).
