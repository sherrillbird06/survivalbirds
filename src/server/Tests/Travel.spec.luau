--!strict
-- Travel: where an arriving player is put, who leaves together, the nearest gate, the clock.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local Travel = require(ReplicatedStorage.Shared.Util.Travel)

local NOW = 1_800_000_000

return function(t: Spec.T)
	t.test(
		"arrival prefers a fresh travel record, then the logout spot in this area, then the main station",
		function()
			local logout = { x = 2000, y = 5, z = 300, area = "SouthEast" }
			local record = { area = "SouthEast", gate = "Medical", at = NOW - 10 }
			local byGate = Travel.arrival("SouthEast", record, logout, NOW)
			t.equal(byGate.kind, "Gate")
			t.equal(byGate.at, Map.METRO.stations.Medical)
			local byLogout = Travel.arrival("SouthEast", nil, logout, NOW)
			t.equal(byLogout.kind, "Logout")
			t.equal(byLogout.at, Vector3.new(2000, 5, 300))
			local main = Travel.arrival("SouthEast", nil, nil, NOW)
			t.equal(main.kind, "Main")
			t.equal(main.at, Areas.LIST.SouthEast.gates[1].at)
		end
	)

	t.test("an expired travel record is ignored", function()
		local record = { area = "North", gate = "RadioTowerHatch", at = NOW - Travel.RECORD_SECONDS - 1 }
		t.equal(Travel.arrival("North", record, nil, NOW).kind, "Main")
		local elsewhere = { area = "Suburbs", gate = "Haven", at = NOW }
		t.equal(Travel.arrival("North", elsewhere, nil, NOW).kind, "Main", "a record for another area")
	end)

	t.test("a logout spot in another area is ignored", function()
		local logout = { x = -5000, y = 5, z = -4000, area = "North" }
		t.equal(Travel.arrival("SouthEast", nil, logout, NOW).kind, "Main")
		local old = { x = 2000, y = 5, z = 300 } -- saved before areas existed: read by position
		t.equal(Travel.arrival("SouthEast", nil, old, NOW).kind, "Logout")
		t.equal(Travel.arrival("North", nil, old, NOW).kind, "Main")
	end)

	t.test("boarders of one train leave together", function()
		local a, b, c = {} :: any, {} :: any, {} :: any
		local groups = Travel.depart({ [a] = "North", [b] = "North", [c] = "Suburbs" })
		t.equal(#groups.North, 2)
		t.truthy(table.find(groups.North, a) and table.find(groups.North, b))
		t.equal(#groups.Suburbs, 1)
		t.equal(groups.SouthEast, nil)
	end)

	t.test("whoever walked off the platform stays behind", function()
		local a, b = {} :: any, {} :: any
		local groups = Travel.depart({ [a] = "North", [b] = "North" }, function(player: Player): boolean
			return player == a
		end)
		t.equal(#groups.North, 1)
		t.equal(groups.North[1], a)
		local none = Travel.depart({ [b] = "Suburbs" }, function(): boolean
			return false
		end)
		t.equal(none.Suburbs, nil, "an empty train doesn't leave")
	end)

	t.test("travel is never a combat-log", function()
		t.equal(Travel.leaveKind(true, true), "Travel")
		t.equal(Travel.leaveKind(true, false), "Travel")
		t.equal(Travel.leaveKind(false, true), "CombatLog")
		t.equal(Travel.leaveKind(false, false), "Quit")
	end)

	t.test("a trip with no gate goes to the logout spot in this area", function()
		local logout = { x = -5000, y = 4, z = -4200, area = "North" }
		local rejoin = { area = "North", at = NOW - 5 }
		local arrival = Travel.arrival("North", rejoin, logout, NOW)
		t.equal(arrival.kind, "Logout")
		t.equal(arrival.at, Vector3.new(-5000, 4, -4200))
		t.equal(Travel.arrival("North", rejoin, nil, NOW).kind, "Main", "no spot: the main station")
	end)

	t.test("only real areas and their own gates can be boarded", function()
		t.truthy(Travel.validBoard("North", nil))
		t.truthy(Travel.validBoard("North", "RailYardHatch"))
		t.truthy(not Travel.validBoard("North", "Medical"), "another area's station")
		t.truthy(not Travel.validBoard("Hub", nil), "the train goes up, not to the hub")
		t.truthy(not Travel.validBoard("Atlantis", nil))
	end)

	t.test("a target in another area points at a station", function()
		local Hub = require(ReplicatedStorage.Shared.Config.Hub)
		local radioTower = Map.SITES.RadioTower.position
		-- in the same area: straight at it
		local at, note = Travel.waypoint("North", Vector3.new(-1500, 0, -3000), radioTower)
		t.equal(at, radioTower)
		t.equal(note, nil)
		-- from the South-east: the nearest station, saying where it's for
		local fromClinic = Map.SITES.Clinic.position
		local gateAt, gateNote = Travel.waypoint("SouthEast", fromClinic, radioTower)
		t.equal(gateAt, (Travel.nearestStation("SouthEast", fromClinic) :: any).at)
		t.truthy(gateNote and string.find(gateNote, "NORTH") ~= nil, "it names the area")
		-- from the Undercroft: the platform's board
		local boardAt, boardNote = Travel.waypoint("Hub", Hub.ORIGIN, radioTower)
		t.equal(boardAt, Hub.ORIGIN + Hub.BOARD)
		t.truthy(boardNote and string.find(boardNote, "NORTH") ~= nil)
	end)

	t.test("trains really leave from Studio only in the game's own places", function()
		t.equal(Travel.canTeleport(false, 0), true, "a live server always sends")
		t.equal(Travel.canTeleport(true, Areas.UNIVERSE_ID), true, "a Studio test of a published place")
		t.equal(Travel.canTeleport(true, 0), false, "a Studio test of a local file")
		t.equal(Travel.canTeleport(true, 123), false, "a Studio test of another game")
	end)

	t.test("the departures board names every stop the board offers, area by area", function()
		local rows = Travel.departures()
		t.equal(#rows, #Areas.SURFACE)
		for i, area in Areas.SURFACE do
			local def = Areas.LIST[area]
			t.equal(rows[i].title, string.upper(def.displayName))
			t.equal(#rows[i].stops, #def.gates)
			for k, gate in def.gates do
				t.equal(rows[i].stops[k], gate.name)
			end
		end
	end)

	t.test("only a failure that can pass is tried again", function()
		t.truthy(Travel.retryable("Failure"))
		t.truthy(Travel.retryable("Flooded"))
		t.truthy(Travel.retryable("GameFull"))
		t.truthy(not Travel.retryable("Unauthorized"), "never going to be allowed")
		t.truthy(not Travel.retryable("GameNotFound"))
		t.truthy(not Travel.retryable("IsTeleporting"), "already on its way")
	end)

	t.test("every quest zone has somewhere to point", function()
		t.equal(Travel.zoneTarget("RadioTower"), Map.SITES.RadioTower.position)
		t.equal(Travel.zoneTarget("ScavCamp"), Map.SITES.FuelDepot.position, "the fuel depot's camp")
		t.equal(Travel.zoneTarget("HospitalAnnex"), Map.SITES.HospitalMain.position)
		local contested = Travel.zoneTarget("Contested")
		t.truthy(
			contested ~= nil and Areas.areaAt(contested :: Vector3) == "SouthEast",
			"a district: its middle"
		)
		t.equal(Travel.zoneTarget("Nowhere"), nil)
	end)

	-- owner, 2026-12-22: trains are the only way home, so a hatch is never the way back
	t.test("the way home is the closest station, never a hatch", function()
		local byRailYardHatch = Travel.nearestStation("North", Vector3.new(5100, 0, -3500))
		t.equal(byRailYardHatch and byRailYardHatch.id, "Uptown")
		local nearMedical = Travel.nearestStation("SouthEast", Vector3.new(-1500, 0, 5000))
		t.equal(nearMedical and nearMedical.id, "Medical")
		for _, area in Areas.SURFACE do
			local shelter = Areas.LIST[area].shelter :: Vector3
			local station = Travel.nearestStation(area, shelter)
			t.equal(station and station.kind, "Station", `{area} has a station to leave from`)
		end
		t.equal(Travel.nearestStation("Hub", Vector3.zero), nil, "the hub has none")
	end)

	t.test("only a trip to the Undercroft counts as coming home", function()
		t.equal(Travel.cameHome("Hub", { area = "Hub", at = NOW }), true)
		t.equal(Travel.cameHome("Hub", nil), false, "joined the game there")
		t.equal(Travel.cameHome("Hub", { area = "North", at = NOW }), false, "a trip that never left")
		t.equal(Travel.cameHome("North", { area = "North", at = NOW }), false, "a trip out")
	end)

	t.test("quitting in a zone's safehouse keeps your place: only the Undercroft is home", function()
		t.equal(Travel.quitKeepsPlace("Suburbs", true), true, "Haven's compound")
		t.equal(Travel.quitKeepsPlace("Suburbs", false), true)
		t.equal(Travel.quitKeepsPlace("Hub", true), false)
		t.equal(Travel.quitKeepsPlace(nil, true), false, "the test range has no areas")
	end)
end
