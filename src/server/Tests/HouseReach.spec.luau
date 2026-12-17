--!strict
-- FloorReach, and the town houses on it: every search spot upstairs in a house (Config/TownLayout,
-- built by assets/blender/scripts/build_houses.py) can be walked to from the head of its stairs by
-- a character two studs wide. The terraced pair's landing once left 0.6 studs between its
-- balustrade and the bedroom wall, which shut in its whole upper floor.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local FloorReach = require(ReplicatedStorage.Shared.Util.FloorReach)
local TownLayout = require(ReplicatedStorage.Shared.Config.TownLayout)

type Box = FloorReach.Box

local SLAB: Box = { position = Vector3.new(0, -0.5, 0), size = Vector3.new(40, 1, 40) } -- top at 0

-- A wall across x = 0 from z = -20 to 20, open from z = g0 to g1.
local function wall(g0: number, g1: number): { Box }
	return {
		SLAB,
		{ position = Vector3.new(0, 5, (g0 - 20) / 2), size = Vector3.new(0.4, 10, g0 + 20) },
		{ position = Vector3.new(0, 5, (g1 + 20) / 2), size = Vector3.new(0.4, 10, 20 - g1) },
	}
end

local FROM = { Vector3.new(-10, 0, 0) }
local ACROSS = Vector3.new(10, 0, 0)

-- The house's stair heads: where each ramp comes up, the floor's height there, and a point just
-- past it on the landing.
local function heads(boxes: { Box }): (number?, { Vector3 })
	local level: number? = nil
	local starts = {}
	for _, box in boxes do
		if box.pitch then
			local low, high = FloorReach.ends(box)
			local run = Vector3.new(high.X - low.X, 0, high.Z - low.Z).Unit
			level = high.Y
			table.insert(starts, high + run * 0.3)
		end
	end
	return level, starts
end

return function(t: Spec.T)
	t.test("walks through a doorway a character fits", function()
		local walk = FloorReach.walk(wall(-2, 2), 0, FROM)
		t.truthy(walk.reaches(ACROSS, 1), "through a 4-stud doorway")
	end)

	t.test("a gap narrower than a character stops it", function()
		local walk = FloorReach.walk(wall(-0.6, 0.6), 0, FROM)
		t.equal(walk.reaches(ACROSS, 1), false, "through a 1.2-stud gap")
		t.truthy(walk.reaches(Vector3.new(-3, 0, 0), 1), "its own side")
	end)

	t.test("steps over a low box but not a waist-high one", function()
		local low = { SLAB, { position = Vector3.new(0, 0.5, 0), size = Vector3.new(1, 1, 40) } }
		t.truthy(FloorReach.walk(low, 0, FROM).reaches(ACROSS, 1), "over a 1-stud box")
		local high = { SLAB, { position = Vector3.new(0, 1.5, 0), size = Vector3.new(1, 3, 40) } }
		t.equal(FloorReach.walk(high, 0, FROM).reaches(ACROSS, 1), false, "over a 3-stud box")
	end)

	t.test("doesn't count a point behind a wall from the far side", function()
		local walk = FloorReach.walk(wall(20, 20), 0, FROM)
		t.truthy(walk.reaches(Vector3.new(-1.5, 1, 0), 3), "in front of the wall")
		t.equal(walk.reaches(Vector3.new(1.5, 1, 0), 3), false, "behind it")
	end)

	t.test("a ramp's ends: its head is the high end of its top face", function()
		local ramp: Box = { position = Vector3.zero, size = Vector3.new(3, 0.6, 17.16), pitch = 0.6511 }
		local low, high = FloorReach.ends(ramp)
		t.truthy(high.Y > low.Y, "head above foot")
		t.truthy(high.Z < low.Z, "a positive pitch climbs toward -Z")
		t.near(high.Y, 0.3 * math.cos(0.6511) + 8.58 * math.sin(0.6511), 0.01, "head height")
	end)

	t.test("walks up off a ramp's head onto the floor at its height", function()
		local ramp: Box =
			{ position = Vector3.new(0, 0, 10), size = Vector3.new(3, 0.6, 17.16), pitch = 0.6511 }
		local _, high = FloorReach.ends(ramp)
		local floor: Box =
			{ position = Vector3.new(0, high.Y - 0.2, high.Z - 6), size = Vector3.new(20, 0.4, 12) }
		local level, starts = heads({ ramp, floor })
		t.truthy(level, "a stair head")
		local walk = FloorReach.walk({ ramp, floor }, level :: number, starts)
		t.truthy(walk.reaches(Vector3.new(6, high.Y, high.Z - 6), 1), "across the landing")
	end)

	local byAsset: { [string]: { Box } } = {}
	for _, entry in TownLayout.COLLIDERS do
		local list = byAsset[entry.asset] or {}
		byAsset[entry.asset] = list
		table.insert(list, { position = entry.position, size = entry.size, pitch = entry.pitch })
	end
	local names = {}
	for name in TownLayout.HOUSES do
		table.insert(names, name)
	end
	table.sort(names)
	local storeyed = {}
	for _, name in names do
		local boxes = byAsset[name] or {}
		local level, starts = heads(boxes)
		if level == nil then
			continue -- one storey
		end
		table.insert(storeyed, name)
		t.test(`{name}: every upstairs search spot is walked to from the stairs`, function()
			local walk = FloorReach.walk(boxes, level :: number, starts)
			local missed, upstairs = {}, 0
			for _, spot in TownLayout.LOOT do
				if spot.asset == name and spot.position.Y > (level :: number) - 1 then
					upstairs += 1
					if not walk.reaches(spot.position, 3) then
						local p = spot.position
						table.insert(missed, string.format("%s (%.1f, %.1f, %.1f)", spot.kind, p.X, p.Y, p.Z))
					end
				end
			end
			t.truthy(upstairs > 0, "spots upstairs")
			t.equal(#missed, 0, `upstairs spots missed: {table.concat(missed, ", ")}`)
		end)
	end
	-- the houses above are found by their stairs: if the layout ever stops writing a stair's pitch,
	-- they'd all drop out and the run would still be green
	t.test("the two-storey houses all have a stair to start from", function()
		for _, family in { "TownTerrace", "TownRender", "TownBoard", "TownFarm" } do
			local found = 0
			for _, name in storeyed do
				if string.sub(name, 1, #family) == family then
					found += 1
				end
			end
			t.equal(found >= 3, true, `{family}: {found} of its kept, damaged and ruin with a stair`)
		end
	end)
end
