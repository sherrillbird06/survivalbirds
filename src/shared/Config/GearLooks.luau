--!strict
-- What the gameplay gear looks like on the body, by rarity (docs/DESIGN_AGENT_PROMPT.md section 2).
-- Worn, Standard and High-End are different models; the rarities between are the same models
-- tinted (dusty, or blacked out for Exotic). Clothing names its own look (Config/Items `look`).
-- AppearanceService dresses every character from what it wears and nothing else. Each style is a
-- Config/Appearance style id in the look key named by `look`.

local Items = require(script.Parent.Items)

export type Slot = { look: string, styles: { [string]: string } }

local GearLooks = {}

GearLooks.SLOTS = table.freeze({
	Chest = {
		look = "chestRig",
		styles = {
			Worn = "PatchedVestField", -- a patched, quilted telogreika vest
			Standard = "RigOlive", -- the canvas chest rig
			Specialized = "FieldRigDusty",
			Superior = "PlateCarrierDusty",
			HighEnd = "PlateCarrierOlive", -- plate bags, magazines, a radio
			Exotic = "PlateCarrierBlack",
		},
	},
	Backpack = {
		look = "backpack",
		styles = {
			Worn = "RopeSackCanvas", -- a kit sack on a rope
			Standard = "RucksackOlive", -- the canvas rucksack with its blanket
			Specialized = "FieldPackDusty",
			Superior = "FramePackDusty",
			HighEnd = "FramePackOlive", -- a framed pack with a shovel and kettle
			Exotic = "FramePackBlack",
		},
	},
	Gloves = {
		look = "gloves",
		styles = {
			Worn = "WoolMittsGrey", -- fingerless knitted mitts
			Standard = "WorkGlovesLeather", -- leather work gloves, canvas gauntlets
			Specialized = "WorkGlovesDusty",
			Superior = "TacGlovesDusty",
			HighEnd = "TacGlovesOlive", -- knuckle armour, a wrist strap
			Exotic = "TacGlovesBlack",
		},
	},
	Holster = { -- the Belt Rig
		look = "belt",
		styles = {
			Worn = "RopeBeltHemp", -- rope, a bag and a tin mug
			Standard = "LeatherBeltField", -- leather, two pouches, a canteen
			Specialized = "LeatherBeltDusty",
			Superior = "BattleBeltDusty",
			HighEnd = "BattleBeltOlive", -- a padded MOLLE belt with pouches
			Exotic = "BattleBeltBlack",
		},
	},
	Boots = {
		look = "boots",
		styles = {
			Worn = "WrappedBootsRag", -- old shoes, shins wound with cloth
			Standard = "KirzaBlack", -- tall tarpaulin boots
			Specialized = "KirzaDusty",
			Superior = "AssaultBootsDusty",
			HighEnd = "AssaultBootsBrown", -- laced, lug soles, a steel shin guard
			Exotic = "AssaultBootsBlack",
		},
	},
} :: { [string]: Slot })

-- The style a piece of gear of this rarity shows as, or nil for a slot without looks.
function GearLooks.style(slot: string, rarity: string): string?
	local entry = GearLooks.SLOTS[slot]
	if entry == nil then
		return nil
	end
	return entry.styles[rarity] or entry.styles.Standard
end

-- What one worn item puts on the body: look key -> style id. Clothing shows its own look; gear
-- shows its slot's style for its rarity; anything else (weapons, the gas mask) shows nothing here.
function GearLooks.lookFor(template: Items.ItemTemplate, rarity: string): { [string]: string }
	if template.kind == "Clothing" then
		return template.look or {}
	end
	local entry = if template.slot then GearLooks.SLOTS[template.slot] else nil
	local style = if template.slot then GearLooks.style(template.slot, rarity) else nil
	return if entry and style then { [entry.look] = style } else {}
end

return GearLooks
