--!strict
-- The light through the day (Config/Sky, Util/Sky): the rules every hour, sky and weather keep.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local SkyConfig = require(ReplicatedStorage.Shared.Config.Sky)
local DayCycle = require(ReplicatedStorage.Shared.Util.DayCycle)
local Sky = require(ReplicatedStorage.Shared.Util.Sky)

local SKIES = { 0, 0.5, 1 }

local function each(run: (hour: number, overcast: number, label: string) -> ())
	for step = 0, 24 * 20 - 1 do
		for _, overcast in SKIES do
			run(step / 20, overcast, `{step / 20} h, {overcast} overcast`)
		end
	end
end

local function same(t: Spec.T, a: Sky.Look, b: Sky.Look, label: string)
	for key, value in pairs(a :: any) do
		local other = (b :: any)[key]
		if type(value) == "number" then
			t.near(value, other, 1e-6, `{label} {key}`)
		else
			t.near((value - other).Magnitude, 0, 1e-3, `{label} {key}`)
		end
	end
end

return function(t: Spec.T)
	t.test("nothing jumps from one second to the next, midnight and the moon switch included", function()
		-- how far a value may move in a second of the fastest phase (night: 0.017 h a second)
		local LIMIT = { airColor = 6, airDecay = 6, cloudColor = 6, shift = 6, bloomSize = 1 }
		for _, overcast in SKIES do
			local before = Sky.at(0, overcast)
			for second = 1, DayCycle.SECONDS do
				local start = DayCycle.elapsedAt(0, DayCycle.SECONDS)
				local now = Sky.at(DayCycle.hourAt(start + second, DayCycle.SECONDS), overcast)
				for key, value in pairs(now :: any) do
					local old = (before :: any)[key]
					local moved = if type(value) == "number"
						then math.abs(value - old)
						else (value - old).Magnitude
					local limit = (LIMIT :: any)[key] or (if type(value) == "number" then 0.05 else 3)
					t.truthy(moved <= limit, `{key} moved {moved} at second {second}, {overcast} overcast`)
				end
				before = now
			end
		end
	end)

	t.test("indoor light is never over outdoor light", function()
		each(function(hour, overcast, label)
			local look = Sky.at(hour, overcast)
			local a, o = look.ambient, look.outdoorAmbient
			t.truthy(a.X <= o.X and a.Y <= o.Y and a.Z <= o.Z, label)
		end)
	end)

	t.test("the tint only ever leans", function()
		each(function(hour, overcast, label)
			local tint = Sky.at(hour, overcast).tint
			t.truthy(math.min(tint.X, tint.Y, tint.Z) >= 230, label)
		end)
	end)

	t.test("the sky never blooms, and rays are for clear days", function()
		each(function(hour, overcast, label)
			local look = Sky.at(hour, overcast)
			t.truthy(look.bloomThreshold >= 0.9, label)
			t.truthy(look.bloom >= 0.2 and look.bloom <= 0.5, label)
			t.truthy(look.bloomSize >= 18 and look.bloomSize <= 30, label)
			t.truthy(look.shadowSoftness >= 0.25 and look.shadowSoftness <= 0.35, label)
			t.equal(look.specular, 1, label)
		end)
		for hour = 0, 23 do
			t.equal(Sky.at(hour, 1).sunRays, 0, `overcast at {hour}`)
			t.equal(Sky.at(hour, 1).disc, 0, `the sun hidden at {hour}`)
		end
	end)

	t.test("blue belongs to blue hour and night", function()
		for hour = 7.5, 17.5, 0.25 do
			for _, overcast in SKIES do
				local look = Sky.at(hour, overcast)
				for _, key in { "shift", "outdoorAmbient", "ambient", "airColor", "cloudColor", "tint" } do
					local c: Vector3 = (look :: any)[key]
					t.truthy(c.Z <= c.X + 6, `{key} at {hour}, {overcast} overcast`)
				end
			end
		end
	end)

	t.test("the moon takes over at the darkest, in grey light", function()
		for _, hour in { SkyConfig.MOON_SWITCH.dusk, SkyConfig.MOON_SWITCH.dawn } do
			t.near(DayCycle.sunAltitude(hour), -17.46, 0.1, "where the engine turns the light round")
			for _, overcast in SKIES do
				local look = Sky.at(hour, overcast)
				t.near(look.shift.X, look.shift.Z, 0.5, "no colour")
				t.truthy(look.brightness < Sky.at(hour - 0.5, overcast).brightness, "dimmer than before")
				t.truthy(look.brightness < Sky.at(hour + 0.5, overcast).brightness, "and than after")
			end
		end
	end)

	t.test("night air is never thicker than 0.4, whatever the weather", function()
		for _, state in SkyConfig.STATES do
			for _, hour in { 18.7, 19.5, 21, 0, 3, 5.3 } do
				t.truthy(Sky.compose(hour, 0, state, state, 0).airDensity <= 0.4, `{state} at {hour}`)
			end
		end
	end)

	t.test("weather is an offset on the hour", function()
		local noon = Sky.at(12, 0)
		same(t, Sky.withWeather(12, 0, "Clear"), noon, "no weather")
		same(t, Sky.withWeather(12, 0, "Overcast"), noon, "the day's sky says how cloudy it is")
		t.truthy(Sky.withWeather(12, 0, "Fog").airDensity > noon.airDensity + 0.1, "fog closes in")
		t.truthy(Sky.withWeather(12, 1, "Storm").brightness < Sky.at(12, 1).brightness * 0.6, "storm dark")
		t.truthy(Sky.withWeather(12, 0, "Rain").disc == 0, "no sun through rain")
		local half = Sky.compose(12, 1, "Rain", "Dust", 0.5)
		same(
			t,
			half,
			Sky.blend(Sky.withWeather(12, 1, "Rain"), Sky.withWeather(12, 1, "Dust"), 0.5),
			"mid-change"
		)
	end)

	t.test("the Undercroft looks the same whatever the hour and the weather", function()
		for _, hour in { 0, 6, 13, 17.5, 21 } do
			for _, state in SkyConfig.STATES do
				same(t, Sky.withUnder(Sky.compose(hour, 0, state, state, 0), 1), SkyConfig.UNDER, state)
			end
		end
		same(t, Sky.withUnder(Sky.at(13, 1), 0), Sky.at(13, 1), "on the surface")
		t.equal(SkyConfig.UNDER.airDensity, 0, "its fog shows only without an Atmosphere")
	end)

	t.test("going down, the air is gone before the fog closes in", function()
		local look = Sky.at(13, 1)
		t.truthy(Sky.withUnder(look, 0.4).fogEnd >= look.fogEnd, "no fog yet")
		t.equal(Sky.withUnder(look, 0.5).airDensity, 0)
		t.truthy(Sky.withUnder(look, 0.75).fogEnd < look.fogEnd, "closing in")
	end)
end
