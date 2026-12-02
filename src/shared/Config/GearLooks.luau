--!strict
-- What the gameplay gear looks like on the body, by rarity (docs/DESIGN_AGENT_PROMPT.md section 2).
-- Worn, Standard and High-End are different models; the rarities between are the same models
-- tinted (dusty, or blacked out for Exotic). Clothing names its own look (Config/Items `look`).
-- AppearanceService dresses every character from what it wears and nothing else. Each style is a
-- Config/Appearance style id in the look key named by `look`.

local Items = require(script.Parent.Items)
local Masks = require(script.Parent.Masks)
local Rarities = require(script.Parent.Rarities)

export type Slot = { look: string, styles: { [string]: string } }
-- One worn item as the dresser sees it: its instance id, template and rolled rarity.
export type WornPiece = { id: string, template: Items.ItemTemplate, rarity: string }

local GearLooks = {}

-- The gas mask: which of the owner's six a rarity wears (Config/Masks), as its baked style.
local maskStyles: { [string]: string } = {}
for _, rarity in Rarities.LIST do
	maskStyles[rarity.id] = Masks.forRarity(rarity.id).asset .. "Baked"
end

GearLooks.SLOTS = table.freeze({
	Mask = { look = "gasMask", styles = maskStyles },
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

-- A dead player's pack standing on the ground (LootService.dropPack): the pathfinder pack, the one
-- whose shoulder strap comes off (the others' straps are modelled round a torso and stick out like
-- legs), in olive for anything better than Standard.
GearLooks.PACK_LEAVES_OFF = table.freeze({ "Strap" })
local PLAIN_PACKS: { [string]: boolean } = { Worn = true, Standard = true }
function GearLooks.packStyle(rarity: string?): string
	local better = rarity ~= nil and Rarities.get(rarity).id == rarity and not PLAIN_PACKS[rarity]
	return if better then "PathfinderOlive" else "PathfinderCanvas"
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

-- Wear slots from the skin out: what's dressed later covers what was dressed before, so a coat goes
-- over the shirt and a one-piece suit (dressed at the first of its slots met here) over both.
GearLooks.LAYERS = table.freeze({
	"Top",
	"Bottom",
	"Outerwear",
	"Boots",
	"Gloves",
	"Chest",
	"Holster",
	"Backpack",
	"Face",
	"Head",
	"Mask",
})

-- The look keys every worn item sets (slot -> piece), outer layers over inner ones; each item once,
-- however many slots it fills.
function GearLooks.dress(worn: { [string]: WornPiece }): { [string]: string }
	local look: { [string]: string } = {}
	local dressed: { [string]: boolean } = {}
	for _, slot in GearLooks.LAYERS do
		local piece = worn[slot]
		if piece and not dressed[piece.id] then
			dressed[piece.id] = true
			for key, style in GearLooks.lookFor(piece.template, piece.rarity) do
				look[key] = style
			end
		end
	end
	if worn.Mask then
		-- a face cover or goggles under a gas mask would poke through it: they stay worn (and
		-- count), they just don't show. "None" rather than left out, so it also takes off the one
		-- an NPC's outfit gave it
		look.faceCover = "None"
		look.eyewear = "None"
	end
	return look
end

return GearLooks
