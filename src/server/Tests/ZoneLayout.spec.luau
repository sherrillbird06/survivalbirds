--!strict
-- The Suburbs zone keeps the spec's layout rules (docs/superpowers/specs/2026-12-23-suburbs-zone-design.md).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Zone = require(ReplicatedStorage.Shared.Config.SuburbsZone)
local ZoneLayout = require(ReplicatedStorage.Shared.Util.ZoneLayout)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)

local JOG = 16 -- studs a second, between a walk (12) and a sprint (21)

local function poi(name: string): Zone.Poi
	for _, entry in Zone.POIS do
		if entry.name == name then
			return entry
		end
	end
	error(`no place called {name}`)
end

local function nearest(spots: { Vector2 }, from: Vector2): number
	local best = math.huge
	for _, spot in spots do
		best = math.min(best, (spot - from).Magnitude)
	end
	return best
end

return function(t: Spec.T)
	t.test("the zone is 1,800 to 3,600 studs across", function()
		local size = Zone.HIGH - Zone.LOW
		t.truthy(size.X >= 1800 and size.X <= 3600, `{size.X} wide`)
		t.truthy(size.Y >= 1800 and size.Y <= 3600, `{size.Y} deep`)
	end)

	t.test("one megastructure, 3 to 5 major places, 8 to 15 minor", function()
		local count = { Mega = 0, Major = 0, Minor = 0 } :: { [string]: number }
		for _, entry in Zone.POIS do
			count[entry.size] += 1
		end
		t.equal(count.Mega, 1, "mega")
		t.truthy(count.Major >= 3 and count.Major <= 5, `{count.Major} major`)
		t.truthy(count.Minor >= 8 and count.Minor <= 15, `{count.Minor} minor`)
	end)

	t.test("every big place has three ways in, one of them covered, and its secrets", function()
		for _, entry in Zone.POIS do
			if entry.size ~= "Minor" then
				local ways: { string } = entry.ways or {}
				t.truthy(#ways >= 3, `{entry.name} has {#ways} ways in`)
				local covered = false
				for _, way in ways do
					covered = covered or string.find(way, "covered") ~= nil
				end
				t.truthy(covered, `{entry.name} has a covered way`)
				local hero: { string } = entry.hero or {}
				t.truthy(#hero >= 2 and #hero <= 3, `{entry.name} hero containers`)
				t.truthy(
					entry.stash and entry.heard and entry.locked,
					`{entry.name} stash, heard cache, locked room`
				)
			end
			t.truthy(#entry.scene > 0, `{entry.name} tells something`)
		end
	end)

	t.test("one or two hotspots", function()
		local hot = 0
		for _, entry in Zone.POIS do
			hot += if entry.tier == 3 then 1 else 0
		end
		t.truthy(hot >= 1 and hot <= 2, `{hot} hotspots`)
	end)

	t.test("landmarks stand 400 to 900 studs from the next", function()
		for _, mark in Zone.LANDMARKS do
			local found = false
			for _, other in Zone.LANDMARKS do
				if other.name == mark.next then
					found = true
					local apart = (other.at - mark.at).Magnitude
					t.truthy(
						apart >= 400 and apart <= 900,
						`{mark.name} to {other.name} is {math.round(apart)}`
					)
				end
			end
			t.truthy(found, `{mark.name} names no landmark after it`)
		end
	end)

	t.test("nowhere is over 720 studs from something to search", function()
		local spots = ZoneLayout.searches()
		for x = Zone.LOW.X, Zone.HIGH.X, 120 do
			for z = Zone.LOW.Y, Zone.HIGH.Y, 120 do
				local far = nearest(spots, Vector2.new(x, z))
				t.truthy(far <= 720, `{x}, {z} is {math.round(far)} from loot`)
			end
		end
	end)

	t.test("something to search every 60 seconds of jogging on every lane", function()
		local spots = ZoneLayout.searches()
		for _, path in Zone.PATHS do
			if path.kind ~= "Rail" then
				for along = 0, ZoneLayout.length(path.points), 60 do
					local at = ZoneLayout.pointAt(path.points, along)
					local far = nearest(spots, at)
					t.truthy(far <= JOG * 30, `{path.name} at {along} is {math.round(far)} from loot`)
				end
			end
		end
	end)

	t.test("the hook car stands about 60 studs from the train doors", function()
		local halt = Zone.HALT
		local dx = math.max(math.abs(halt.car.X - halt.at.X) - halt.length / 2, 0)
		local apart = Vector2.new(dx, halt.car.Y - halt.at.Y).Magnitude
		t.truthy(apart > 40 and apart < 70, `{math.round(apart)} studs`)
	end)

	t.test("no garage roof within 150 studs of the platform", function()
		local halt = Zone.HALT
		for _, cell in ZoneLayout.cells() do
			local dx = math.max(math.abs(cell.at.X - halt.at.X) - halt.length / 2 - cell.size.X / 2, 0)
			local dz = math.max(math.abs(cell.at.Y - halt.at.Y) - cell.size.Z / 2, 0)
			t.truthy(
				math.sqrt(dx * dx + dz * dz) >= 150,
				`a garage of the {cell.row} row overlooks the doors`
			)
		end
	end)

	t.test("the freight siding is across the zone from the halt and off the hotspots", function()
		t.truthy((Zone.SIDING.at - Zone.HALT.at).Magnitude > 900, "far from the halt")
		t.truthy((Zone.SIDING.at - Vector2.new(500, -81)).Magnitude > 360, "off the boss's alley")
		t.truthy((Zone.SIDING.at - poi("GasPoint").at).Magnitude > 360, "off the gas point")
	end)

	t.test("every rail line leaves the zone for a neighbour, none stops short", function()
		local reached: { [string]: boolean } = {}
		for _, exit in Zone.RAIL_EXITS do
			local points = ZoneLayout.path(exit.path).points
			local at = if exit.first then points[1] else points[#points]
			local edge =
				math.min(at.X - Zone.LOW.X, Zone.HIGH.X - at.X, at.Y - Zone.LOW.Y, Zone.HIGH.Y - at.Y)
			t.near(edge, 0, 0.01, `{exit.path} to {exit.to}`)
			t.truthy((Areas.LIST :: any)[exit.to], `{exit.to} is an area`)
			reached[`{exit.path} {exit.first}`] = true
		end
		t.truthy(reached["Track true"] and reached["Track false"], "both ends of the line")
		t.truthy(reached["Spur false"], "the freight spur's far end")
		local spur, line = ZoneLayout.path("Spur").points, ZoneLayout.path("Track").points
		t.near((ZoneLayout.toPath(line, spur[1])), 0, 0.01, "the spur leaves the line")
		t.truthy((ZoneLayout.toPath(spur, Zone.SIDING.at)) < 6, "the siding is on the spur")
	end)

	t.test("no train climbs steeper than one in sixteen, and the ravine is bridged", function()
		local spur = ZoneLayout.path("Spur").points
		local long, last = ZoneLayout.length(spur), nil :: number?
		for along = 0, long, 10 do
			local y = ZoneLayout.railHeight(along)
			if last then
				t.truthy(math.abs(y - last) / 10 <= 0.0625, `{along}: {math.abs(y - last) / 10}`)
			end
			last = y
			local at = ZoneLayout.pointAt(spur, along)
			local ground = ZoneLayout.height(at.X, at.Y)
			local bridged = along >= Zone.RAIL_BRIDGE.from and along <= Zone.RAIL_BRIDGE.to
			if not bridged then
				t.near(ground, y, 0.6, `the bed at {along}`)
			else
				t.truthy(ground < y + 0.6, `under the bridge at {along}`)
			end
		end
	end)

	t.test("the cooperative is six rows or more, brick and metal, with one burned", function()
		local rows, kinds, burned = 0, {} :: { [string]: boolean }, 0
		for _, row in Zone.GARAGES.rows do
			rows += if row.double then 2 else 1
			kinds[row.kind] = true
			burned += if row.burned then 1 else 0
		end
		t.truthy(rows >= 6, `{rows} rows`)
		t.truthy(kinds.Brick and kinds.Metal and kinds.Workshop, "every kind")
		t.equal(burned, 1, "burned rows")
		t.truthy(#Zone.GARAGES.gates >= 6, "ways in")
	end)

	t.test("the boss's alley is 240 by 80 with three ways in and nothing built in it", function()
		local alley = Zone.ALLEY
		t.equal(alley.high.X - alley.low.X, 240, "long")
		t.equal(alley.high.Y - alley.low.Y, 80, "wide")
		t.equal(#alley.ways, 3, "ways in")
		for _, cell in ZoneLayout.cells() do
			local half = Vector2.new(cell.size.X, cell.size.Z) / 2
			local inX = cell.at.X + half.X > alley.low.X + 0.1 and cell.at.X - half.X < alley.high.X - 0.1
			local inZ = cell.at.Y + half.Y > alley.low.Y + 0.1 and cell.at.Y - half.Y < alley.high.Y - 0.1
			t.truthy(not (inX and inZ), `a garage of the {cell.row} row stands in the alley at {cell.at}`)
		end
	end)

	t.test("houses keep off the lanes and each other, and two in three open", function()
		local lots = ZoneLayout.lots()
		local open = 0
		for i, lot in lots do
			open += if lot.open then 1 else 0
			for k = i + 1, #lots do
				t.truthy((lots[k].at - lot.at).Magnitude > 40, `{lot.name} touches {lots[k].name}`)
			end
			for _, path in Zone.PATHS do
				local off = ZoneLayout.toPath(path.points, lot.at)
				t.truthy(off > path.width / 2 + lot.size.X / 2, `{lot.name} stands on {path.name}`)
			end
		end
		t.truthy(#lots >= 40, `{#lots} houses`)
		t.truthy(open / #lots >= 0.6, `{open} of {#lots} open`)
	end)

	t.test("the bank is level at the platform and the culvert runs through it", function()
		t.near(ZoneLayout.height(-140, 211), Zone.BANK.height, 0.01, "under the platform")
		t.near(ZoneLayout.height(0, 200), Zone.BANK.height, 0.01, "under the track")
		t.equal(ZoneLayout.solid(Zone.CULVERT.x, -10, 200), false, "the culvert is open")
		t.equal(ZoneLayout.solid(Zone.CULVERT.x, 0, 200), true, "the bank lies over it")
	end)

	t.test("a lane is never too steep to walk or drive", function()
		for _, path in Zone.PATHS do
			if path.kind == "Lane" or path.kind == "Asphalt" then
				local last: number? = nil
				for along = 0, ZoneLayout.length(path.points), 8 do
					local at = ZoneLayout.pointAt(path.points, along)
					local y = ZoneLayout.height(at.X, at.Y)
					if last then
						t.truthy(
							math.abs(y - last) / 8 < 0.42,
							`{path.name} at {along} rises {math.abs(y - last) / 8}`
						)
					end
					last = y
				end
			end
		end
	end)

	t.test("paths measure from end to end", function()
		local line = { Vector2.new(0, 0), Vector2.new(30, 0), Vector2.new(30, 40) }
		t.equal(ZoneLayout.length(line), 70)
		local off, along = ZoneLayout.toPath(line, Vector2.new(34, 20))
		t.near(off, 4, 0.001)
		t.near(along, 50, 0.001)
		local at, way = ZoneLayout.pointAt(line, 50)
		t.near(at.Y, 20, 0.001)
		t.near(way.Y, 1, 0.001)
	end)
end
