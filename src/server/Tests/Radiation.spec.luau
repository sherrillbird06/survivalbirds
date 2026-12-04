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

local SURFACE = { "North", "Suburbs", "SouthEast" }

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

	t.test("the air by every way up is clean, so no arrival starts in radiation", function()
		for _, id in SURFACE do
			for _, gate in Areas.LIST[id].gates do
				t.equal(Radiation.levelAt(gate.at), 0, `{gate.name} comes up in clean air`)
				local near = gate.at + Vector3.new(Radiation.GATE_CLEAN_RADIUS - 5, 0, 0)
				t.equal(Radiation.levelAt(near), 0, `{gate.name}'s yard is clean`)
			end
		end
		local uptown = Map.METRO.stations.Uptown
		-- a station's way down is off to one side of its hall: the street opening and its corners
		t.equal(Radiation.levelAt(uptown + Vector3.new(-38, 0, -47)), 0, "the station's street entrance")
		t.equal(Radiation.levelAt(uptown + Vector3.new(-60, 0, -60)), 0, "the far corner of its stairs")
		t.equal(Radiation.districtLevelAt(uptown), 2, "the Financial Ruins around Uptown are still hot")
		t.equal(Radiation.levelAt(uptown + Vector3.new(0, 0, -300)), 2, "a walk from the station it's hot")
	end)

	t.test("loot rolls by the district, never a way up's clean yard", function()
		local uptown = Map.METRO.stations.Uptown
		t.equal(Radiation.levelAt(uptown), 0, "you breathe easy at the station")
		t.equal(Radiation.lootLevelAt(uptown), 2, "but its lair still drops hot-zone loot")
		t.equal(
			Radiation.lootLevelAt(uptown + Vector3.new(0, Map.METRO.floorY, 0)),
			2,
			"down in the hall too"
		)
	end)

	t.test("every shelter is clean air", function()
		local Pvp = require(ReplicatedStorage.Shared.Config.Pvp)
		t.truthy(table.isfrozen(Pvp.SAFE_ZONES), "nobody can quietly add or drop a safe zone")
		for _, zone in Pvp.SAFE_ZONES do
			if zone ~= "Undercroft" then
				t.truthy(table.find(Radiation.SHELTERED_ZONES, zone) ~= nil, zone)
			end
		end
	end)

	t.test("fallout makes the open air one level hotter, never past deadly", function()
		t.equal(Radiation.withWeather(0, "Fallout", false), 1, "clean air turns light")
		t.equal(Radiation.withWeather(2, "Fallout", false), 3, "hot turns deadly")
		t.equal(Radiation.withWeather(3, "Fallout", false), 3, "deadly stays deadly")
		t.equal(Radiation.withWeather(2, "Fallout", true), 2, "under cover it's the same")
		t.equal(Radiation.withWeather(2, "Rain", false), 2, "other weather changes nothing")
		t.equal(Radiation.withWeather(0, "Storm", false), 0)
	end)

	t.test("a way up's yard counts as cover, so nobody arrives into fallout", function()
		for _, id in SURFACE do
			for _, gate in Areas.LIST[id].gates do
				t.truthy(Radiation.byWayUp(gate.at), gate.name)
			end
		end
		t.truthy(not Radiation.byWayUp(centre("Contested")), "the Contested Zone is open")
	end)

	t.test("each level has a word for the board", function()
		t.equal(Radiation.describe(0), "CLEAN AIR")
		t.equal(Radiation.describe(1), "LIGHT")
		t.equal(Radiation.describe(2), "HOT")
		t.equal(Radiation.describe(3), "DEADLY")
	end)
end
