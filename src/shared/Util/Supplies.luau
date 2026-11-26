--!strict
-- Which stacks a take draws from (pure). "found" (quests, recipes, keycards) never touches issued
-- kit, so the respawn kit can't be turned into scrip or loot; "issuedFirst" (the mask's filters)
-- burns the issued stack before any found one, so found filters stay yours to sell.

local Types = require(script.Parent.Parent.Types)

export type Mode = "found" | "issuedFirst" | "any"
export type Take = { index: number, units: number }

local Supplies = {}

local function counts(item: Types.ItemInstance, mode: Mode): boolean
	return mode ~= "found" or not item.issued
end

-- Units of `itemId` in `items` a take in `mode` could use (worn items included; plan skips them).
function Supplies.count(items: { Types.ItemInstance }, itemId: string, mode: Mode): number
	local total = 0
	for _, item in items do
		if item.itemId == itemId and counts(item, mode) then
			total += item.count or 1
		end
	end
	return total
end

-- The stacks to take up to `amount` units from, in order: newest first (as the pack always has),
-- issued stacks ahead of found ones for "issuedFirst". Worn items are never taken.
function Supplies.plan(
	items: { Types.ItemInstance },
	itemId: string,
	amount: number,
	mode: Mode,
	isWorn: (instanceId: string) -> boolean
): { Take }
	local order: { number } = {}
	for index = #items, 1, -1 do
		local item = items[index]
		if item.itemId == itemId and counts(item, mode) and not isWorn(item.id) then
			table.insert(order, index)
		end
	end
	if mode == "issuedFirst" then
		table.sort(order, function(a: number, b: number): boolean
			local ia, ib = items[a].issued == true, items[b].issued == true
			if ia ~= ib then
				return ia
			end
			return a > b
		end)
	end
	local plan: { Take } = {}
	local left = amount
	for _, index in order do
		if left <= 0 then
			break
		end
		local use = math.min(items[index].count or 1, left)
		table.insert(plan, { index = index, units = use })
		left -= use
	end
	return plan
end

return Supplies
