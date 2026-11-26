--!strict
-- ItemRoll: clothing rolls and clothing in loot tables.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local ItemRoll = require(ReplicatedStorage.Shared.Util.ItemRoll)

local HELMET: Items.ItemTemplate = {
	id = "Shirt_Worn", -- any real clothing id: the roll only reads the template it's given
	displayName = "Test helmet",
	kind = "Clothing",
	description = "",
	icon = "HLM",
	weight = 1.5,
	slot = "Head",
	pool = "Military",
	effects = {
		{ stat = "armor", min = 6, max = 12 } :: Items.Effect,
		{ stat = "concealment", min = 0.1, max = 0.2 } :: Items.Effect,
	},
}

return function(t: Spec.T)
	t.test("clothing roll scales with rarity", function()
		local worn = ItemRoll.clothing(HELMET, "Worn", Random.new(7))
		local high = ItemRoll.clothing(HELMET, "HighEnd", Random.new(7))
		t.equal(worn.rarity, "Worn")
		t.equal(high.rarity, "HighEnd")
		t.truthy(worn.rolls.armor < high.rolls.armor, "Worn armour below High-End")
		t.truthy(worn.rolls.concealment < high.rolls.concealment, "Worn concealment below High-End")
		t.equal(worn.rolls.armor, math.floor(worn.rolls.armor), "armour is whole")
		t.equal(worn.level, 0)
		t.equal(worn.talent, nil)
	end)

	t.test("clothing without effects rolls nothing", function()
		local shirt = Items.get("Shirt_Worn") :: Items.ItemTemplate
		local roll = ItemRoll.clothing(shirt, "Exotic", Random.new(1))
		t.equal(next(roll.rolls), nil)
	end)

	t.test("loot Clothing:<pool> picks only that pool's clothing", function()
		local rolls = ItemRoll.rollTable({
			rolls = 50,
			level = 100,
			rarityBias = 0,
			entries = { { item = "Clothing:Civilian", weight = 1 } },
		}, Random.new(3))
		t.equal(#rolls, 50)
		for _, roll in rolls do
			local template = Items.get(roll.itemId) :: Items.ItemTemplate
			t.equal(template.kind, "Clothing", roll.itemId)
			t.equal(template.pool, "Civilian", roll.itemId)
			t.equal(roll.level, 0, "clothing goes through ItemRoll.clothing")
		end
	end)
end
