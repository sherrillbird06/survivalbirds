--!strict
-- Loot pays for the air (testers, 2026-12-02): emptier and plainer in clean air, fuller and better
-- the worse it gets, guns in the hot zones, and filters worth finding everywhere.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Loot = require(ReplicatedStorage.Shared.Config.Loot)
local LootTables = require(ReplicatedStorage.Shared.Config.LootTables)

return function(t: Spec.T)
	t.test("worse air, better finds", function()
		for level = 1, 3 do
			local before, here = Loot.LEVELS[level - 1], Loot.LEVELS[level]
			t.truthy(here.emptyChance < before.emptyChance, `level {level} is emptier less`)
			t.truthy(here.level > before.level, `level {level} scores higher`)
			t.truthy(here.bias > before.bias, `level {level} is rarer`)
			t.truthy(here.extraRoll > before.extraRoll, `level {level} finds more`)
			t.truthy(here.filterChance > before.filterChance, `level {level} has more filters`)
		end
	end)

	t.test("the guns are in the hot zones", function()
		t.equal(Loot.LEVELS[0].weaponChance, 0)
		t.equal(Loot.LEVELS[1].weaponChance, 0)
		t.truthy(Loot.LEVELS[2].weaponChance > 0, "hot air has guns")
		t.truthy(Loot.LEVELS[3].weaponChance > Loot.LEVELS[2].weaponChance, "deadly air more")
	end)

	t.test("levels out of range clamp", function()
		t.equal(Loot.forLevel(9), Loot.LEVELS[3])
		t.equal(Loot.forLevel(-1), Loot.LEVELS[0])
		t.equal(Loot.forLevel(4), Loot.LEVELS[3], "the vault's air rolls as deadly")
	end)

	t.test("filters are a fair share of a house's finds", function()
		local house = LootTables.get("House")
		t.truthy(house ~= nil, "houses have a table")
		local total, filters = 0, 0
		for _, entry in (house :: any).entries do
			total += entry.weight
			if entry.item == "Filter" then
				filters += entry.weight
			end
		end
		t.truthy(filters / total >= 0.15, `filter share {filters / total}`)
	end)
end
