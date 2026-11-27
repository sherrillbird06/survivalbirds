--!strict
-- What an NPC wears (pure): real clothing items picked slot by slot from its faction's `wear`
-- (Config/Factions), so what you see on a body is what can drop off it (LootService).

local Items = require(script.Parent.Parent.Config.Items)

-- Per wear slot: worn `chance` of the time, one of `ids` (item ids), at one of `rarities`
-- (Standard when there are none). A gas mask's rarity picks which mask it is (Config/Masks).
export type Wear = { [string]: { chance: number, ids: { string }, rarities: { string }? } }

-- A worn piece and its rarity: what the body shows and what can drop off it (LootService).
export type Worn = { item: string, rarity: string }

local Outfit = {}

-- Slot -> item id, a one-piece listed under every slot it fills. Slots are tried in the pack's
-- order; a piece whose slots are already taken (a hazmat suit under a cap) isn't worn.
function Outfit.pick(wear: Wear, rng: Random): { [string]: string }
	local picks: { [string]: string } = {}
	for _, slot in Items.WEAR_SLOTS do
		local entry = wear[slot]
		if entry and #entry.ids > 0 and picks[slot] == nil and rng:NextNumber() < entry.chance then
			local itemId = entry.ids[rng:NextInteger(1, #entry.ids)]
			local template = Items.get(itemId)
			if template then
				local slots = Items.slotsOf(template)
				local free = true
				for _, covered in slots do
					if picks[covered] ~= nil then
						free = false
					end
				end
				if free then
					for _, covered in slots do
						picks[covered] = itemId
					end
				end
			end
		end
	end
	return picks
end

-- The picks with a rarity each, rolled from the `rarities` of the entry that listed the piece. A
-- one-piece is one item: every slot it fills has the same rarity.
function Outfit.dressed(picks: { [string]: string }, wear: Wear, rng: Random): { [string]: Worn }
	local rarityOf: { [string]: string } = {}
	local dressed: { [string]: Worn } = {}
	for _, slot in Items.WEAR_SLOTS do
		local itemId = picks[slot]
		if itemId then
			local rarity = rarityOf[itemId]
			if rarity == nil then
				local template = Items.get(itemId)
				local options: { string }? = nil
				local slots: { string } = if template then Items.slotsOf(template) else { slot }
				for _, covered in slots do
					local entry = wear[covered]
					if entry and table.find(entry.ids, itemId) then
						options = entry.rarities
						break
					end
				end
				rarity = if options and #options > 0
					then options[rng:NextInteger(1, #options)]
					else "Standard"
				rarityOf[itemId] = rarity
			end
			dressed[slot] = { item = itemId, rarity = rarity :: string }
		end
	end
	return dressed
end

return Outfit
