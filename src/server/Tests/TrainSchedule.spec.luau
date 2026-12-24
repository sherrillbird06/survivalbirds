--!strict
-- TrainSchedule: when each station's train comes, how long it stands there, and where it is.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Trains = require(ReplicatedStorage.Shared.Config.Trains)
local TrainSchedule = require(ReplicatedStorage.Shared.Util.TrainSchedule)

return function(t: Spec.T)
	local stops = Trains.FIRST + Trains.APPROACH -- the first train stands at the platform from here

	t.test("a train comes in, waits, and goes", function()
		t.equal(TrainSchedule.at(0, 1, 1), "Away", "none yet")
		t.equal(TrainSchedule.at(Trains.FIRST - 0.1, 1, 1), "Away")
		t.equal(TrainSchedule.at(Trains.FIRST, 1, 1), "Arriving")
		t.equal(TrainSchedule.at(stops, 1, 1), "Stopped")
		t.equal(TrainSchedule.at(stops + Trains.STOP - 0.1, 1, 1), "Stopped")
		t.equal(TrainSchedule.at(stops + Trains.STOP, 1, 1), "Leaving")
		t.equal(TrainSchedule.at(stops + Trains.STOP + Trains.LEAVE, 1, 1), "Away")
	end)

	t.test("another comes every time, for as long as the server runs", function()
		for _, trip in { 1, 2, 50, 200 } do
			t.equal(TrainSchedule.at(stops + trip * Trains.EVERY + 1, 1, 1), "Stopped", `trip {trip}`)
		end
	end)

	t.test("it stops long enough to board and comes often enough to wait for", function()
		t.truthy(Trains.STOP >= 45 and Trains.STOP <= 60, "45 to 60 s at the platform")
		t.truthy(Trains.EVERY >= 360 and Trains.EVERY <= 600, "6 to 10 minutes apart")
	end)

	t.test("an area's stations never have a train at the same time", function()
		for second = 0, Trains.FIRST + 2 * Trains.EVERY do
			local here = 0
			for index = 1, 3 do
				here += if TrainSchedule.at(second, index, 3) == "Away" then 0 else 1
			end
			t.truthy(here <= 1, `{here} trains in at {second} s`)
		end
	end)

	t.test("the time spent in a phase counts from its start", function()
		local _, arriving = TrainSchedule.at(Trains.FIRST + 2, 1, 1)
		t.near(arriving, 2, 1e-6)
		local _, stopped = TrainSchedule.at(stops + 5, 1, 1)
		t.near(stopped, 5, 1e-6)
	end)

	t.test("the wait for the next train", function()
		t.near(TrainSchedule.untilNext(0, 1, 1), Trains.FIRST, 1e-6)
		t.near(TrainSchedule.untilNext(Trains.FIRST, 1, 1), 0, 1e-6)
		t.near(TrainSchedule.untilNext(Trains.FIRST + 1, 1, 1), Trains.EVERY - 1, 1e-6)
		t.near(TrainSchedule.untilNext(0, 2, 2), Trains.FIRST + Trains.EVERY / 2, 1e-6)
	end)

	t.test("it rolls in from the tunnel, stands at the platform, and rolls back out", function()
		t.near(TrainSchedule.offset("Arriving", 0), Trains.RUN, 1e-6)
		t.near(TrainSchedule.offset("Arriving", Trains.APPROACH), 0, 1e-6)
		t.equal(TrainSchedule.offset("Stopped", 10), 0)
		t.near(TrainSchedule.offset("Leaving", 0), 0, 1e-6)
		t.near(TrainSchedule.offset("Leaving", Trains.LEAVE), Trains.RUN, 1e-6)
		local last = math.huge
		for step = 0, 20 do
			local at = TrainSchedule.offset("Arriving", Trains.APPROACH * step / 20)
			t.truthy(at <= last, "never backs away while coming in")
			last = at
		end
	end)

	t.test("every station out there has a track, boarded beside the car and not inside it", function()
		for _, area in Areas.SURFACE do
			for _, gate in Areas.LIST[area].gates do
				if gate.kind ~= "Station" then
					continue
				end
				local track = TrainSchedule.track(gate.id)
				t.truthy(track ~= nil, `{gate.id} has a track`)
				local found = track :: TrainSchedule.Track
				local from = found.stop:PointToObjectSpace(found.platform)
				t.truthy(math.abs(from.Z) > Trains.CAR.Z / 2, `{gate.id}: outside the car`)
				t.truthy(math.abs(from.Z) < Trains.CAR.Z / 2 + 4, `{gate.id}: within reach of it`)
				t.near(
					math.abs(found.stop.XVector:Dot(found.out)),
					1,
					1e-4,
					`{gate.id}: runs along its track`
				)
				t.truthy((found.platform - gate.at).Magnitude < 80, `{gate.id}: under its entrance`)
			end
		end
		local haven = TrainSchedule.track("Haven") :: TrainSchedule.Track
		t.equal(haven.out, Vector3.xAxis, "Haven's tunnel goes east to Central")
		t.equal(haven.stop.Position.Y, Map.METRO.floorY)
		t.equal(TrainSchedule.track("Nowhere"), nil)
	end)
end
