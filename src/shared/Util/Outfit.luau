--!strict
-- What an NPC wears (pure): real clothing items picked slot by slot from its faction's `wear`
-- (Config/Factions), so what you see on a body is what can drop off it (LootService).

local Items = require(script.Parent.Parent.Config.Items)

-- Per wear slot: worn `chance` of the time, one of `ids` (clothing item ids).
export type Wear = { [string]: { chance: number, ids: { string } } }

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

return Outfit
