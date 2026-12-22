--!strict
-- The look of the sky as numbers (Config/Sky): the keyed hours of the clear and the overcast sky,
-- mixed, then the weather's offsets and the Undercroft's dark laid over them. Pure: SkyController
-- writes what this returns to Lighting.

local SkyConfig = require(script.Parent.Parent.Config.Sky)
local DayCycle = require(script.Parent.DayCycle)

export type Look = SkyConfig.Look

local Sky = {}

local function lerp(a: number, b: number, t: number): number
	return a + (b - a) * t
end

local function luminance(c: Vector3): number
	return 0.2126 * c.X + 0.7152 * c.Y + 0.0722 * c.Z
end

-- `toward`'s hue at `from`'s brightness, so a weather's colour never lights up the night.
local function hueOf(from: Vector3, toward: Vector3): Vector3
	return (toward * (luminance(from) / math.max(luminance(toward), 1e-3))):Min(Vector3.one * 255)
end

function Sky.blend(a: Look, b: Look, t: number): Look
	if t <= 0 or a == b then
		return a
	elseif t >= 1 then
		return b
	end
	local out: { [string]: any } = {}
	for key, value in pairs(a :: any) do
		local other = (b :: any)[key]
		out[key] = if type(value) == "number" then lerp(value, other, t) else value:Lerp(other, t)
	end
	return out :: any
end

-- One sky's keys at an hour (0-24), easing in and out of each and wrapping past midnight.
local function atHour(keys: { SkyConfig.Key }, hour: number): Look
	local h = hour % 24
	local count = #keys
	local index = count
	for i, key in keys do
		if key.hour > h then
			index = i - 1
			break
		end
	end
	local from, to = keys[index], keys[index % count + 1]
	local t = (h - from.hour) / ((to.hour - from.hour) % 24)
	return Sky.blend(from.look, to.look, 0.5 - 0.5 * math.cos(math.pi * t))
end

-- The light at an hour under a sky `overcast` of the way from clear (0) to overcast (1).
function Sky.at(hour: number, overcast: number): Look
	if overcast <= 0 then
		return atHour(SkyConfig.KEYS.Clear, hour)
	elseif overcast >= 1 then
		return atHour(SkyConfig.KEYS.Overcast, hour)
	end
	return Sky.blend(atHour(SkyConfig.KEYS.Clear, hour), atHour(SkyConfig.KEYS.Overcast, hour), overcast)
end

-- The light at an hour with a weather's offsets on it.
function Sky.withWeather(hour: number, overcast: number, state: string): Look
	local weather = SkyConfig.WEATHER[state]
	if weather == nil then
		return Sky.at(hour, overcast)
	end
	local base = Sky.at(hour, math.max(overcast, weather.overcast or 0))
	if weather.scale == nil and weather.add == nil and weather.hue == nil then
		return base
	end
	local out = table.clone(base) :: any
	local scale: { [string]: number } = weather.scale or {}
	local add: { [string]: number } = weather.add or {}
	local hue: { [string]: { color: Vector3, amount: number } } = weather.hue or {}
	for key, factor in scale do
		out[key] *= factor
	end
	for key, value in add do
		out[key] += value
	end
	for key, turn in hue do
		local current: Vector3 = out[key]
		-- a tint is a filter, not a light: it turns to the colour itself
		local target = if key == "tint" then turn.color else hueOf(current, turn.color)
		out[key] = current:Lerp(target, turn.amount)
	end
	return out
end

-- Everything on the surface: the hour, the day's sky, and the weather changing from `state` to
-- `nextState` (`blend` of the way).
function Sky.compose(hour: number, overcast: number, state: string, nextState: string, blend: number): Look
	local look = Sky.withWeather(hour, overcast, state)
	if blend > 0 and nextState ~= state then
		look = Sky.blend(look, Sky.withWeather(hour, overcast, nextState), blend)
	end
	local limit = SkyConfig.NIGHT_AIR
	if look.airDensity > limit.density and DayCycle.sunAltitude(hour) < 0 then
		-- the cap comes in as the sun sets, all of it by `below`
		local night = math.clamp(DayCycle.sunAltitude(hour) / limit.below, 0, 1)
		look = table.clone(look) :: any
		look.airDensity = lerp(look.airDensity, limit.density, night)
	end
	return look
end

-- Going down into the Undercroft, `under` of the way: the sky's light goes out. The air thins to
-- nothing over the first half; the station's own fog closes in over the second (an Atmosphere and
-- fog never show together).
function Sky.withUnder(look: Look, under: number): Look
	if under <= 0 then
		return look
	elseif under >= 1 then
		return SkyConfig.UNDER
	end
	local out = Sky.blend(look, SkyConfig.UNDER, under)
	local thin = math.clamp(under * 2, 0, 1)
	local close = math.clamp(under * 2 - 1, 0, 1)
	out.airDensity = lerp(look.airDensity, 0, thin)
	out.fogColor = SkyConfig.UNDER.fogColor
	out.fogStart = lerp(look.fogStart, SkyConfig.UNDER.fogStart, close)
	out.fogEnd = look.fogEnd * (SkyConfig.UNDER.fogEnd / look.fogEnd) ^ close
	return out
end

return table.freeze(Sky)
