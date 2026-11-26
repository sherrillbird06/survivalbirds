--!strict
-- The issued kit's hand-out rule (pure). A kit is due for a new survivor and after a death (or a
-- logout mid-fight); a rejoin or a respawn without one gets nothing, so a burnt filter isn't
-- replaced by leaving and coming back. When due, only the pieces with no issued instance go out.

local Types = require(script.Parent.Parent.Types)
local Wearables = require(script.Parent.Parent.Config.Wearables)

local Kit = {}

function Kit.toGrant(
	inventory: { Types.ItemInstance },
	due: boolean,
	kit: { Wearables.KitEntry }
): { Wearables.KitEntry }
	local grant: { Wearables.KitEntry } = {}
	if not due then
		return grant
	end
	for _, entry in kit do
		local have = false
		for _, item in inventory do
			if item.issued and item.itemId == entry.item then
				have = true
				break
			end
		end
		if not have then
			table.insert(grant, entry)
		end
	end
	return grant
end

return Kit
