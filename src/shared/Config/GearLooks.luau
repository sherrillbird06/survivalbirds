--!strict
-- What the gameplay gear looks like on the body, by rarity (docs/DESIGN_AGENT_PROMPT.md section 2).
-- Worn, Standard and High-End are different models; the rarities between are the same models
-- tinted (dusty, or blacked out for Exotic). AppearanceService lays these over the saved look, so
-- the carrier or pack you have equipped is what everyone sees, whatever the customizer says for
-- that slot. Each entry is a Config/Appearance style id in the slot named by `look`.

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
} :: { [string]: Slot })

-- The gear slots that change the body, in a fixed order (the mask is AppearanceService's own).
GearLooks.ORDER = table.freeze({ "Mask", "Chest", "Backpack" })

-- The style a piece of gear of this rarity shows as, or nil for a slot without looks.
function GearLooks.style(slot: string, rarity: string): string?
	local entry = GearLooks.SLOTS[slot]
	if entry == nil then
		return nil
	end
	return entry.styles[rarity] or entry.styles.Standard
end

return GearLooks
