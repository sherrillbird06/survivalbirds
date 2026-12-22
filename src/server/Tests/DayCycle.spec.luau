--!strict
-- The day/night clock (Config/Game.DAY_CYCLE) and the lamps that follow it (Config/NightLights).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local CYCLE = require(ReplicatedStorage.Shared.Config.Game).DAY_CYCLE
local Map = require(ReplicatedStorage.Shared.Config.Map)
local NightLights = require(ReplicatedStorage.Shared.Config.NightLights)
local DayCycle = require(ReplicatedStorage.Shared.Util.DayCycle)
local NightLight = require(ReplicatedStorage.Shared.Util.NightLight)

local DAY = 48 * 60

return function(t: Spec.T)
	t.test("a day is 48 minutes: day 30, dusk 4, night 10, dawn 4", function()
		t.equal(DayCycle.SECONDS, DAY)
		local starts = { Dawn = 0, Day = 4 * 60, Dusk = 34 * 60, Night = 38 * 60 }
		for _, phase in CYCLE.phases do
			t.near(DayCycle.hourAt(starts[phase.name], DAY), phase.from, 1e-6, phase.name)
		end
		t.near(DayCycle.hourAt(DAY + 100, DAY), DayCycle.hourAt(100, DAY), 1e-9, "and round again")
	end)

	t.test("the phases meet where the sun crosses +6 and -12 degrees", function()
		local edges = { Dawn = -12, Day = 6, Dusk = 6, Night = -12 }
		for _, phase in CYCLE.phases do
			t.near(DayCycle.sunAltitude(phase.from), edges[phase.name], 0.05, phase.name)
		end
		t.near(DayCycle.sunAltitude(12), 61.5, 1e-6, "noon")
	end)

	t.test("the clock only runs forward, with no jump", function()
		local before = DayCycle.hourAt(0, DAY)
		for second = 1, DAY do
			local hour = DayCycle.hourAt(second, DAY)
			local step = (hour - before) % 24
			t.truthy(step > 0 and step < 0.02, `at {second} s: {step}`)
			before = hour
		end
	end)

	t.test("elapsedAt undoes hourAt", function()
		for hour = 0, 23.75, 0.25 do
			t.near(DayCycle.hourAt(DayCycle.elapsedAt(hour, DAY), DAY), hour, 1e-6, `{hour}`)
		end
	end)

	t.test("about two days in three are overcast, the same everywhere", function()
		local grey = 0
		for day = 1, 2000 do
			local state = DayCycle.skyOf(day)
			t.equal(state, DayCycle.skyOf(day))
			grey += if state == "Overcast" then 1 else 0
		end
		t.near(grey / 2000, 0.65, 0.04)
	end)

	t.test("the sky turns over 90 seconds", function()
		t.equal(DayCycle.overcast(0, "Overcast", 0), 0)
		t.near(DayCycle.overcast(0, "Overcast", 45), 0.5, 1e-6)
		t.equal(DayCycle.overcast(0, "Overcast", 90), 1)
		t.equal(DayCycle.overcast(1, "Clear", 500), 0)
		t.near(DayCycle.overcast(0.4, "Clear", 0), 0.4, 1e-6, "turned back half way: no jump")
		t.equal(DayCycle.overcast(1, nil, 0), 1, "unpublished: overcast, the usual sky")
	end)

	t.test("the lamps come on one by one after dark and are out by day", function()
		local first, last = nil :: number?, nil :: number?
		for second = DayCycle.elapsedAt(12, DAY), DayCycle.elapsedAt(23, DAY) do
			local hour = DayCycle.hourAt(second, DAY)
			if first == nil and NightLight.isOn(hour, 0, DAY) then
				first = second
				local altitude = DayCycle.sunAltitude(hour)
				t.truthy(altitude <= -4 and altitude >= -6, `first at {altitude} degrees`)
			end
			if last == nil and NightLight.isOn(hour, 1, DAY) then
				last = second
			end
		end
		t.near((last or 0) - (first or 0), NightLights.SWITCH.stagger, 1.5)
		for _, turn in { 0, 0.5, 1 } do
			t.truthy(NightLight.isOn(0, turn, DAY) and NightLight.isOn(4.5, turn, DAY), "all night")
			t.truthy(not NightLight.isOn(5.75, turn, DAY), "out by the time the sun nears the horizon")
			t.truthy(not NightLight.isOn(12, turn, DAY) and not NightLight.isOn(18, turn, DAY), "by day")
		end
	end)

	t.test("streets are lit where people live and nowhere else", function()
		for _, name in NightLights.SETTLEMENTS do
			local at = Map.SITES[name].position
			t.truthy(NightLight.inSettlement(at.X + 60, at.Z), name)
		end
		local ruin = Map.SITES.Collapsed.position
		t.equal(NightLight.inSettlement(ruin.X, ruin.Z), false)
	end)
end
