--!strict
-- Items: the wear slots and clothing lookups.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Items = require(ReplicatedStorage.Shared.Config.Items)

return function(t: Spec.T)
	t.test("slotsOf defaults to the single slot", function()
		local pistol = Items.get("P9Sidearm")
		t.truthy(pistol, "P9Sidearm exists")
		local slots = Items.slotsOf(pistol :: Items.ItemTemplate)
		t.equal(#slots, 1)
		t.equal(slots[1], "Sidearm")
	end)

	t.test("slotsOf returns every slot of a one-piece", function()
		local coveralls: Items.ItemTemplate = {
			id = "TestCoveralls",
			displayName = "Test coveralls",
			kind = "Clothing",
			description = "",
			icon = "CVR",
			weight = 1,
			slot = "Top",
			slots = { "Top", "Bottom" },
		}
		local slots = Items.slotsOf(coveralls)
		t.equal(#slots, 2)
		t.equal(slots[1], "Top")
		t.equal(slots[2], "Bottom")
	end)

	t.test("clothingIn filters by pool", function()
		local civilian = Items.clothingIn("Civilian")
		t.truthy(#civilian > 0, "the worn shirt and trousers are civilian")
		for _, template in civilian do
			t.equal(template.kind, "Clothing", template.id)
			t.equal(template.pool, "Civilian", template.id)
		end
		t.equal(#Items.clothingIn("NoSuchPool"), 0)
	end)

	t.test("WEAR_SLOTS has eleven entries", function()
		t.equal(#Items.WEAR_SLOTS, 11)
		for _, slot in Items.WEAR_SLOTS do
			t.truthy(Items.SLOT_NAMES[slot], `{slot} has a display name`)
		end
		t.equal(Items.SLOT_NAMES.Mask, "Gas mask")
		t.equal(Items.SLOT_NAMES.Chest, "Vest")
		t.equal(Items.SLOT_NAMES.Holster, "Belt")
		t.equal(Items.SLOT_NAMES.Backpack, "Pack")
	end)
end
