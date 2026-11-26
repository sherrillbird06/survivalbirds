--!strict
-- GearStats: clothing adds to the totals, within the caps.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Types = require(ReplicatedStorage.Shared.Types)
local GearStats = require(ReplicatedStorage.Shared.Util.GearStats)
local Wearables = require(ReplicatedStorage.Shared.Config.Wearables)

local function worn(id: string, rolls: { [string]: number }): Types.ItemInstance
	return { id = id, itemId = "Shirt_Worn", rarity = "Standard", level = 0, rolls = rolls }
end

return function(t: Spec.T)
	t.test("compute adds clothing armour to the pool", function()
		local stats = GearStats.compute({ worn("a", { armor = 8 }), worn("b", { armor = 4, carry = 5 }) })
		t.equal(stats.armor, 12)
		t.equal(stats.carry, 65, "pockets add to the base carry of 60")
	end)

	t.test("compute caps concealment and radResist", function()
		local stats = GearStats.compute({
			worn("a", { concealment = 0.3, radResist = 0.3 }),
			worn("b", { concealment = 0.3, radResist = 0.3 }),
			worn("c", { concealment = 0.3, radResist = 0.3 }),
		})
		t.near(stats.concealment, Wearables.CONCEALMENT_CAP, 1e-9)
		t.near(stats.radResist, Wearables.RAD_RESIST_CAP, 1e-9)
	end)

	t.test("a gear round trip never gains armour", function()
		-- 36 of 61 after a hit; take the plate off (61 -> 1 max) and put it back on
		local down = GearStats.armorAfterChange(36, 61, 1)
		local back = GearStats.armorAfterChange(down, 1, 61)
		t.truthy(back <= 36, `round trip ended at {back}`)
		t.equal(GearStats.armorAfterChange(61, 61, 1), 1, "full stays full")
		t.equal(GearStats.armorAfterChange(1, 1, 61), 61, "full stays full")
	end)
end
