--!strict
-- Putting things on across wear slots (pure). The equipped map is slot -> instance id; a one-piece
-- (coveralls, a hazmat suit) is listed under every slot it fills.

local WearSlots = {}

-- The map with `instanceId` in each of `slots`, and the ids it took off: anything that held one of
-- those slots comes off entirely, from every slot it held. The map passed in isn't changed.
function WearSlots.occupy(
	equipped: { [string]: string },
	instanceId: string,
	slots: { string }
): ({ [string]: string }, { string })
	local displaced: { string } = {}
	for _, slot in slots do
		local current = equipped[slot]
		if current and current ~= instanceId and not table.find(displaced, current) then
			table.insert(displaced, current)
		end
	end
	local result: { [string]: string } = {}
	for slot, id in equipped do
		if id ~= instanceId and not table.find(displaced, id) then
			result[slot] = id
		end
	end
	for _, slot in slots do
		result[slot] = instanceId
	end
	return result, displaced
end

-- The map without `instanceId` in any slot.
function WearSlots.release(equipped: { [string]: string }, instanceId: string): { [string]: string }
	local result: { [string]: string } = {}
	for slot, id in equipped do
		if id ~= instanceId then
			result[slot] = id
		end
	end
	return result
end

-- Whether `instanceId` is worn in any slot.
function WearSlots.isWorn(equipped: { [string]: string }, instanceId: string): boolean
	for _, id in equipped do
		if id == instanceId then
			return true
		end
	end
	return false
end

return WearSlots
