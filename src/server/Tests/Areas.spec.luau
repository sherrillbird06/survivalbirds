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

	t.test("sites and spawns sort into areas", function()
		for id, site in Map.SITES do
			t.truthy(Areas.areaAt(site.position) ~= nil, `site {id} is in an area`)
		end
		for index, spawn in Map.SPAWNS do
			-- metro spawns stand at a station rather than a position
			local at = spawn.position or (spawn.station and Map.METRO.stations[spawn.station])
			t.truthy(at ~= nil and Areas.areaAt(at) ~= nil, `spawn {index} is in an area`)
		end
		for _, roost in Map.APEX_ROOSTS do
			t.truthy(Areas.areaAt(roost) ~= nil, `roost {roost} is in an area`)
		end
	end)

	t.test("the North shelter is safe", function()
		local Pvp = require(ReplicatedStorage.Shared.Config.Pvp)
		local shelter = Map.SITES.Shelter
		t.truthy(shelter ~= nil, "the North has a shelter site")
		t.equal(Areas.LIST.North.shelter, shelter and shelter.position)
		t.truthy(table.find(Pvp.SAFE_ZONES, "Shelter") ~= nil, "its zone is a safe zone")
		t.equal(Areas.LIST.Suburbs.shelter, Map.SITES.Haven.position)
		t.equal(Areas.LIST.SouthEast.shelter, Map.SITES.Clinic.position)
	end)

	t.test("a border wall is in pieces no longer than a part can be", function()
		local Edges = require(game:GetService("ServerScriptService").Server.Services.MapService.Edges)
		local pieces = Edges.pieces(-7168, 7168)
		t.truthy(#pieces >= 7, "14,336 studs takes several")
		local at = -7168
		for _, piece in pieces do
			t.equal(piece[1], at, "no gap")
			t.truthy(piece[2] - piece[1] <= 2048, "each within a part's 2,048")
			at = piece[2]
		end
		t.equal(at, 7168, "to the end")
	end)

	t.test("a crop keeps only what is in the area", function()
		local keep = Areas.keeps("SouthEast")
		t.truthy(keep(Map.SITES.Clinic.position), "the Clinic stays in the South-east")
		t.truthy(not keep(Map.SITES.Haven.position), "Haven goes")
		t.truthy(keep(Vector3.new(-3072 + 40, 0, 0)), "just inside the border stays")
		t.truthy(not keep(Vector3.new(-3072 - 200, 0, 0)), "well past the border goes")
		t.truthy(not keep(Vector3.new(0, 0, -1024 - 200)), "the North goes")
	end)
end
