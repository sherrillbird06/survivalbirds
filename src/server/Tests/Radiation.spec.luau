--!strict
-- Radiation by district (testers, 2026-12-02: "a good portion of the map shouldn't be radiated"):
-- clean air in a third of the surface and in every area, worse in steps toward the Contested Zone.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local Radiation = require(ReplicatedStorage.Shared.Config.Radiation)

local function centre(id: string): Vector3
	local district = Map.district(id)
	assert(district, id)
	local r = district.rect
	return Vector3.new((r.x0 + r.x1) / 2, 0, (r.z0 + r.z1) / 2)
end

return function(t: Spec.T)
	t.test("every district has a level from clean to deadly", function()
		for _, district in Map.DISTRICTS do
			local level = Radiation.DISTRICT_LEVEL[district.id]
			t.truthy(type(level) == "number" and level >= 0 and level <= 3, `{district.id} has a level`)
		end
	end)

	t.test("a third of the surface is clean air", function()
		local clean, total = 0, 0
		for _, district in Map.DISTRICTS do
			local r = district.rect
			local size = (r.x1 - r.x0) * (r.z1 - r.z0)
			total += size
			if Radiation.DISTRICT_LEVEL[district.id] == 0 then
				clean += size
			end
		end
		t.truthy(clean / total >= 1 / 3, `clean share {clean / total}`)
	end)

	t.test("every area has clean air somewhere", function()
		for _, id in Areas.SURFACE do
			local found = false
			for _, district in Areas.LIST[id].districts do
				if Radiation.DISTRICT_LEVEL[district] == 0 then
					found = true
				end
			end
			t.truthy(found, `{id} has a clean district`)
		end
	end)

	t.test("the air where you stand", function()
		t.equal(Radiation.levelAt(Map.SITES.Haven.position), 0, "Haven is clean")
		t.equal(Radiation.levelAt(centre("Contested")), 3, "the Contested Zone is deadly")
		t.equal(Radiation.levelAt(centre("Financial")), 2, "the Financial Ruins are hot")
		t.equal(Radiation.levelAt(Vector3.new(99999, 0, 99999)), 1, "off the districts is light")
		t.truthy(table.find(Radiation.SHELTERED_ZONES, "Shelter") ~= nil, "the North shelter is clean")
	end)

	t.test("each level has a word for the board", function()
		t.equal(Radiation.describe(0), "CLEAN AIR")
		t.equal(Radiation.describe(1), "LIGHT")
		t.equal(Radiation.describe(2), "HOT")
		t.equal(Radiation.describe(3), "DEADLY")
	end)
end
