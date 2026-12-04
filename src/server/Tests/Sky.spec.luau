--!strict
-- Times of day and weather looks (docs/superpowers/specs/2026-12-04-sky-weather-design.md).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local SkyConfig = require(ReplicatedStorage.Shared.Config.Sky)
local Sky = require(ReplicatedStorage.Shared.Util.Sky)

local NUMBERS = {
	"brightness",
	"exposure",
	"fogStart",
	"fogEnd",
	"cloudCover",
	"cloudDensity",
	"saturation",
	"contrast",
	"gradeBrightness",
	"bloom",
	"sunRays",
	"specular",
}
local COLORS = { "ambient", "outdoorAmbient", "colorShiftTop", "fogColor", "cloudColor", "gradeTint" }

local function same(t: Spec.T, a: Sky.Look, b: Sky.Look, tolerance: number, label: string)
	for _, key in NUMBERS do
		t.near(
			(a :: any)[key],
			(b :: any)[key],
			tolerance * math.max(1, math.abs((b :: any)[key])),
			`{label} {key}`
		)
	end
	for _, key in COLORS do
		local x: Color3, y: Color3 = (a :: any)[key], (b :: any)[key]
		t.near(x.R, y.R, tolerance, `{label} {key}.R`)
		t.near(x.G, y.G, tolerance, `{label} {key}.G`)
		t.near(x.B, y.B, tolerance, `{label} {key}.B`)
	end
end

return function(t: Spec.T)
	t.test("the day wraps at midnight", function()
		same(t, Sky.atHour(23.999), Sky.atHour(0.001), 1e-2, "midnight")
	end)

	t.test("the day is continuous between every pair of keys", function()
		for step = 0, 24 * 60 - 1 do
			local hour = step / 60
			same(t, Sky.atHour(hour), Sky.atHour(hour + 1 / 600), 0.03, `at {hour}`)
		end
	end)

	t.test("golden hour is warmer than midday", function()
		local golden = Sky.atHour(17.5).fogColor
		local noon = Sky.atHour(13).fogColor
		t.truthy(golden.R - golden.B > noon.R - noon.B, "fog warmth")
		local gt = Sky.atHour(17.5).gradeTint
		local nt = Sky.atHour(13).gradeTint
		t.truthy(gt.R - gt.B > nt.R - nt.B, "grade warmth")
	end)

	t.test("night is darker than dawn and than noon", function()
		t.truthy(Sky.atHour(0).brightness < Sky.atHour(6.5).brightness, "dawn")
		t.truthy(Sky.atHour(6.5).brightness < Sky.atHour(13).brightness, "noon")
	end)

	t.test("blend returns its ends", function()
		local a, b = Sky.atHour(2), Sky.atHour(14)
		same(t, Sky.blend(a, b, 0), a, 1e-6, "t=0")
		same(t, Sky.blend(a, b, 1), b, 1e-6, "t=1")
	end)

	t.test("every weather state has a look, and none at zero amount", function()
		local look = Sky.atHour(15)
		for _, state in SkyConfig.STATES do
			t.truthy(SkyConfig.WEATHER[state] ~= nil, state)
			same(t, Sky.withWeather(look, state, 0), look, 1e-6, state)
			Sky.withWeather(look, state, 1)
		end
	end)

	t.test("weather changes the look: fog closes in, rain shines", function()
		local look = Sky.atHour(15)
		t.truthy(Sky.withWeather(look, "Fog", 1).fogEnd < look.fogEnd * 0.6, "fog bank")
		t.truthy(Sky.withWeather(look, "Rain", 1).specular > look.specular, "wet sheen")
		t.truthy(Sky.withWeather(look, "Storm", 1).brightness < look.brightness, "storm dark")
	end)

	t.test("the fog thins before the forest haze comes up", function()
		local look = Sky.atHour(15)
		t.equal(Sky.withAir(look, 0).atmosphere, nil, "streets")
		t.equal(Sky.withAir(look, 0.4).atmosphere, nil, "still thinning")
		local forest = Sky.withAir(look, 1)
		t.truthy(forest.atmosphere ~= nil and forest.atmosphere.density > 0, "haze")
		t.truthy(forest.fogEnd > look.fogEnd * 4, "fog gone")
	end)

	t.test("underground is dark whatever the sky", function()
		for _, hour in { 0, 6, 13, 17.5 } do
			local look = Sky.withWeather(Sky.atHour(hour), "Clear", 1)
			t.truthy(Sky.withUnder(look, 1).brightness < 0.2, `hour {hour}`)
		end
		same(t, Sky.withUnder(Sky.atHour(13), 0), Sky.atHour(13), 1e-6, "on the surface")
	end)

	t.test("the Undercroft looks the same whatever the hour and the weather", function()
		-- underground, everything that reaches the eye comes from the station, not the sky
		local SEEN = {
			"brightness",
			"exposure",
			"fogStart",
			"fogEnd",
			"saturation",
			"contrast",
			"gradeBrightness",
			"bloom",
			"sunRays",
			"diffuse",
			"specular",
		}
		local SEEN_COLORS = { "ambient", "outdoorAmbient", "fogColor", "gradeTint" }
		local base = Sky.withUnder(Sky.withWeather(Sky.atHour(13), "Clear", 1), 1) :: any
		for _, hour in { 0, 6, 13, 17.5, 21 } do
			for _, state in SkyConfig.STATES do
				local look = Sky.withUnder(Sky.withWeather(Sky.atHour(hour), state, 1), 1) :: any
				for _, key in SEEN do
					t.near(look[key], base[key], 1e-6, `{state} at {hour}: {key}`)
				end
				for _, key in SEEN_COLORS do
					local x: Color3, y: Color3 = look[key], base[key]
					t.near(x.R, y.R, 1e-6, `{state} at {hour}: {key}.R`)
					t.near(x.G, y.G, 1e-6, `{state} at {hour}: {key}.G`)
					t.near(x.B, y.B, 1e-6, `{state} at {hour}: {key}.B`)
				end
			end
		end
	end)

	t.test("compose is the hour, then the weather blend, then the air and the ground", function()
		local hour = 9.25
		local a = Sky.withWeather(Sky.atHour(hour), "Rain", 1)
		local b = Sky.withWeather(Sky.atHour(hour), "Dust", 1)
		same(t, Sky.compose(hour, "Rain", "Dust", 0.5, 0, 0), Sky.blend(a, b, 0.5), 1e-6, "mid-change")
	end)
end
