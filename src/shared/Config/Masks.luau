--!strict
-- The owner's six gas masks (docs/superpowers/specs/2026-11-26-gas-masks-design.md), baked by
-- assets/blender/scripts/build_masks.py into ReplicatedStorage.Assets.Gear.<asset>. A gas mask's
-- rarity picks which one is worn, from worn civilian to military panoramic; `visor` is its glass
-- (round eyepieces, one panoramic lens, or none: the HUD fogs and dirties only glass), `hood`
-- whether it covers the hair.

export type Visor = "Round" | "Panoramic" | "None"
export type Mask = { asset: string, visor: Visor, hood: boolean }

local BY_RARITY: { [string]: Mask } = {
	Worn = { asset = "MaskGM41Shakhta", visor = "Round", hood = false }, -- the issued kit's GM-41
	Standard = { asset = "MaskGM41SBokovoy", visor = "Round", hood = false },
	Specialized = { asset = "MaskIMPSavan", visor = "None", hood = true }, -- no glass in it
	Superior = { asset = "MaskIMPStrannik", visor = "Round", hood = true },
	HighEnd = { asset = "MaskPV12Dvoyka", visor = "Panoramic", hood = false },
	Exotic = { asset = "MaskPV9Panorama", visor = "Panoramic", hood = false },
}

local BY_ASSET: { [string]: Mask } = {}
local ASSETS: { string } = {}
for _, mask in BY_RARITY do
	BY_ASSET[mask.asset] = mask
	table.insert(ASSETS, mask.asset)
end
table.sort(ASSETS)

local Masks = {}

Masks.ASSETS = table.freeze(ASSETS)
-- Seconds after a mask is put on or taken off that the character is redressed: with the redress's
-- own 0.15 s coalesce, the mask changes as the hands reach the face (Config/Clips MaskOn, MaskOff).
Masks.SWAP_AT = 0.45

-- The mask a gas mask of this rarity is; an unknown rarity wears the Worn one.
function Masks.forRarity(rarity: string): Mask
	return BY_RARITY[rarity] or BY_RARITY.Worn
end

-- The visor frame for a worn mask asset (the character's MaskModel attribute).
function Masks.visorOf(asset: string?): Visor
	local mask = if asset then BY_ASSET[asset] else nil
	return if mask then mask.visor else "None"
end

-- Whether a worn mask asset has glass to fog, dirty and wipe (the IMP Savan's shroud has none; nor
-- does a mask whose model hasn't arrived yet).
function Masks.hasGlass(asset: string?): boolean
	return Masks.visorOf(asset) ~= "None"
end

return table.freeze(Masks)
