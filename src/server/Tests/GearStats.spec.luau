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
end
