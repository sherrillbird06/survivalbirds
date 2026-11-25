--!strict
-- What each item looks like where it lies, and its pack icon. The models are
-- ReplicatedStorage.Assets.Pickups (assets/blender/scripts/build_pickups.py, imported by
-- scripts/studio/import_pickups.luau); each icon is rendered from the same model
-- (assets/ui/icons). Weapons lie as their own model, the respirator as the worn mask and the pack
-- as the worn pack (LootController); anything without a model keeps the plain marker, and anything
-- without an icon keeps its glyph.

local Items = require(script.Parent.Items)

-- item id -> pickup model
local BY_ITEM: { [string]: string } = {
	Filter = "Filter",
	Medkit = "Medkit",
	GunOil = "GunOil",
	ArmorKit = "ArmorKit",
	Chemicals = "Chemicals",
	Electronics = "Electronics",
	Valuables = "Valuables",
	Scrap = "Scrap",
	Cloth = "Cloth",
	MutantGland = "MutantGland",
	GloamGland = "GloamGland",
	ChitinPlate = "ChitinPlate",
	BoneShard = "BoneShard",
	HarrowTalon = "HarrowTalon",
	BunkerKeycard = "Keycard",
	Ammo9mm = "AmmoNine",
	Ammo556 = "AmmoFive",
	Ammo762 = "AmmoSeven",
	MedicalSupplies = "MedicalSupplies",
}

-- gear slot -> pickup model (every brand's piece looks the same lying down)
local BY_SLOT: { [string]: string } = {
	Gloves = "Gloves",
	Boots = "Boots",
	Holster = "BeltRig",
	Chest = "PlateCarrier",
}

-- pickup model -> pack icon (256 x 256, uploaded from assets/ui/icons)
local ICONS: { [string]: string } = {
	AmmoFive = "rbxassetid://132121565748566",
	AmmoNine = "rbxassetid://105258530835709",
	AmmoSeven = "rbxassetid://107995108632488",
	ArmorKit = "rbxassetid://105752880181001",
	BeltRig = "rbxassetid://117198567706960",
	BoneShard = "rbxassetid://86007246959343",
	Boots = "rbxassetid://109789964318750",
	Chemicals = "rbxassetid://74330166867409",
	ChitinPlate = "rbxassetid://82536468159773",
	Cloth = "rbxassetid://118847601092909",
	Electronics = "rbxassetid://92231792610954",
	Filter = "rbxassetid://81221432671879",
	GloamGland = "rbxassetid://94961772947708",
	Gloves = "rbxassetid://131291837939649",
	GunOil = "rbxassetid://106312470891885",
	HarrowTalon = "rbxassetid://128570727136433",
	Keycard = "rbxassetid://129351980481898",
	MedicalSupplies = "rbxassetid://81861268569355",
	Medkit = "rbxassetid://98912230276792",
	MutantGland = "rbxassetid://102396028630512",
	PlateCarrier = "rbxassetid://128301687870570",
	Scrap = "rbxassetid://114626893602962",
	Valuables = "rbxassetid://73312554210600",
}

local Pickups = {}

-- the mask (Shared/Models) a dropped respirator is shown as, and the pack in Assets.Gear
Pickups.MASK_MODEL = "Mask_GM41_Shakhta"
Pickups.BACKPACK_MODEL = "Backpack"

-- The item's model in Assets.Pickups, if it has one.
function Pickups.model(itemId: string): string?
	local direct = BY_ITEM[itemId]
	if direct then
		return direct
	end
	local template = Items.get(itemId)
	if template and template.kind == "Gear" and template.slot then
		return BY_SLOT[template.slot]
	end
	return nil
end

-- The item's pack icon, if it has one.
function Pickups.icon(itemId: string): string?
	local model = Pickups.model(itemId)
	return if model then ICONS[model] else nil
end

return table.freeze(Pickups)
