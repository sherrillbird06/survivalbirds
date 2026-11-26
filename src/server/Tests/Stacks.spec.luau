--!strict
-- Stacks: which item instances may merge into one stack.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Types = require(ReplicatedStorage.Shared.Types)
local ItemRoll = require(ReplicatedStorage.Shared.Util.ItemRoll)

local function filter(id: string, issued: boolean?, contaminated: boolean?): Types.ItemInstance
	return {
		id = id,
		itemId = "Filter",
		rarity = "Standard",
		level = 0,
		rolls = {},
		count = 1,
		issued = issued,
		contaminated = contaminated,
	}
end

return function(t: Spec.T)
	t.test("issued and found stacks don't merge", function()
		t.equal(ItemRoll.canMerge(filter("a", true), filter("b")), false)
		t.equal(ItemRoll.canMerge(filter("a"), filter("b", true)), false)
	end)

	t.test("two found stacks merge", function()
		t.equal(ItemRoll.canMerge(filter("a"), filter("b")), true)
		t.equal(ItemRoll.canMerge(filter("a", true), filter("b", true)), true, "two issued stacks merge")
	end)

	t.test("contaminated and clean stacks don't merge", function()
		t.equal(ItemRoll.canMerge(filter("a", nil, true), filter("b")), false)
	end)

	t.test("different items don't merge", function()
		local other = filter("b")
		other.itemId = "Bandage"
		t.equal(ItemRoll.canMerge(filter("a"), other), false)
	end)
end
