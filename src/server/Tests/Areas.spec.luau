--!strict
-- Areas: the surface split into places (docs/superpowers/specs/2026-11-27-world-split-design.md).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Hub = require(ReplicatedStorage.Shared.Config.Hub)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)

local SURFACE = { "North", "Suburbs", "SouthEast" }

return function(t: Spec.T)
	t.test("each district is in exactly one area", function()
		for _, district in Map.DISTRICTS do
			local found = 0
			for _, id in SURFACE do
				if table.find(Areas.LIST[id].districts, district.id) then
					found += 1
				end
			end
			t.equal(found, 1, district.id)
		end
	end)

	t.test("areaAt finds the area of a site", function()
		t.equal(Areas.areaAt(Map.SITES.Haven.position), "Suburbs")
		t.equal(Areas.areaAt(Map.SITES.Clinic.position), "SouthEast")
		t.equal(Areas.areaAt(Map.SITES.RadioTower.position), "North")
		t.equal(Areas.areaAt(Map.SITES.Vault7.position), "SouthEast")
		t.equal(Areas.areaAt(Hub.ORIGIN), "Suburbs", "the Undercroft lies under Haven")
		t.truthy(Areas.contains("North", Map.SITES.MilitiaPost.position))
		t.truthy(not Areas.contains("North", Map.SITES.Haven.position))
	end)

	t.test("every area has a gate and a shelter", function()
		for _, id in SURFACE do
			local area = Areas.LIST[id]
			t.truthy(#area.gates >= 1, `{id} has a gate`)
			local shelter = area.shelter
			t.truthy(shelter ~= nil and Areas.areaAt(shelter) == id, `{id}'s shelter is inside it`)
			for _, gate in area.gates do
				t.equal(Areas.areaAt(gate.at), id, `{id}'s gate {gate.id} is inside it`)
			end
		end
		t.equal(Areas.placeIdOf("Hub"), 108937878322735, "the root place is the Undercroft")
	end)
end
