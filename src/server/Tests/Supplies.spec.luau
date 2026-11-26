--!strict
-- Supplies: which stacks a take draws from. Issued kit never pays a quest or a recipe; the mask
-- burns the issued filter before a found one.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Types = require(ReplicatedStorage.Shared.Types)
local Supplies = require(ReplicatedStorage.Shared.Util.Supplies)

local function filter(id: string, count: number, issued: boolean?): Types.ItemInstance
	return {
		id = id,
		itemId = "Filter",
		rarity = "Standard",
		level = 0,
		rolls = {},
		count = count,
		issued = issued,
	}
end

local function never(_: string): boolean
	return false
end

local function units(plan: { Supplies.Take }): number
	local total = 0
	for _, take in plan do
		total += take.units
	end
	return total
end

return function(t: Spec.T)
	t.test("found takes skip issued stacks", function()
		local items = { filter("kit", 1, true), filter("a", 2) }
		t.equal(Supplies.count(items, "Filter", "found"), 2)
		local plan = Supplies.plan(items, "Filter", 3, "found", never)
		t.equal(units(plan), 2, "only the found pair")
		for _, take in plan do
			t.equal(items[take.index].issued, nil, "never the issued stack")
		end
	end)

	t.test("the mask burns the issued filter first", function()
		local items = { filter("kit", 1, true), filter("a", 2) }
		t.equal(Supplies.count(items, "Filter", "any"), 3)
		local plan = Supplies.plan(items, "Filter", 1, "issuedFirst", never)
		t.equal(#plan, 1)
		t.equal(items[plan[1].index].id, "kit")
	end)

	t.test("worn items are never taken", function()
		local items = { filter("a", 2) }
		local plan = Supplies.plan(items, "Filter", 1, "found", function(id: string): boolean
			return id == "a"
		end)
		t.equal(#plan, 0)
	end)
end
