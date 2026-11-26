# Gear tiers kit

What the gameplay gear looks like on the body by rarity (docs/DESIGN_AGENT_PROMPT.md section 2).
Realistic, Metro-spirited: Soviet surplus, hand repairs, grime. Built by
`assets/blender/scripts/build_gear_tiers.py` on the weapons-kit pipeline (`weapon_lib`): one mesh
(boots: two) and one baked PBR set per asset, graded for the game's light.

    blender -b --factory-startup --python assets/blender/scripts/build_gear_tiers.py -- . <Asset> [geo|mat|full]

Outputs: `assets/export/weapons/<Asset>.fbx/.glb/.json`, `assets/textures/weapons/<Asset>/`,
`assets/blender/Weapons_<Asset>.blend`, previews in `assets/blender/previews/weapons/`.

## Tiers

Worn, Standard and High-End are different models; Specialized, Superior and Exotic are tints of
them (`Config/GearLooks`). The Standard chest rig and rucksack are the weapons kit's
(`build_gear_chestrig.py`, `build_gear_backpack.py`).

| Slot | Worn | Standard | High-End |
|---|---|---|---|
| Chest | PatchedVest: quilted telogreika vest, leather/canvas/wool patches, cord loops, a pocket | ChestRig | PlateCarrier: plate bags, padded shoulders, cummerbund, triple mag pouch, admin pouch, radio and whip antenna, drag handle |
| Pack | RopeSack: a canvas sidor gathered at the neck, its rope over both shoulders to the bottom corners | Rucksack | FramePack: canvas pack on a steel tube frame, blanket roll, entrenching shovel, kettle, gas-mask bag |
| Belt Rig | RopeBelt: two turns of rope, a drawstring bag, a tin mug, a knife loop | LeatherBelt: leather, two canvas pouches, a canteen, a knife frog | BattleBelt: padded MOLLE sleeve, magazine, medical and dump pouches, canteen, knife loop |
| Gloves | WoolMitts: fingerless knitted mitts, darned | WorkGloves: leather, canvas gauntlets | TacGloves: nylon, leather palm, rubber knuckle armour, wrist strap |
| Boots | WrappedBoots: old shoes, shins wound with cloth and twine | Kirza: tall tarpaulin boots | CombatBoots: laced leather, lug soles, a steel shin guard |

Tints (`Config/Accessories`): as baked, Dusty (232, 222, 200) and Blacked (118, 120, 124), set on
the SurfaceAppearance's Color by `Util/Look`.

## Fit and mounting

Everything is modelled on the R15 fit rig (`weapon_lib.r15_fit_rig`, clothed chest 2.24 x 1.24 x
1.72) in UpperTorso space, then placed relative to the part it is worn on by
`scripts/studio/import_gear_tiers.luau`:

| Worn on | Part centre in modelling space (Blender) |
|---|---|
| UpperTorso | (0, 0, 0) |
| LowerTorso | (0, 0, -1.0) |
| Hand (both) | (1.5, 0, -1.48) |
| LowerLeg (both) | (0.5, 0, -3.0) |
| Foot (both) | (0.5, 0, -3.745) |

Roblox's importer mirrors X: Blender +X comes in on the character's left (the fit rig's labels
are right). The belts are built for the right and mirrored, so the knife loop sits on the left
hip. Gloves and boots are symmetric and go on both sides.

Each Gear model is one MeshPart named `Cloth` with `FitsR15` (no chin squash) and a
SurfaceAppearance marked `Painted` (so Look tints it). Boots are `<Asset>Shaft` and `<Asset>Foot`.

## Triangles

| Asset | Tris |
|---|---|
| PatchedVest | 9.0k |
| PlateCarrier | 6.7k |
| RopeSack | ~5k |
| FramePack | see the .json manifest |
| belts, gloves, boots | 1.2k-3.7k |

## Uploads

Models as Open Cloud Model assets, maps as images; the ids are in
`scripts/studio/import_gear_tiers.luau`.
