--!strict
-- The look of the sky as numbers (Config/Sky): the keyed hours blended by the time of day, then
-- the weather, the forest's air and the Undercroft's dark laid over them. Pure: SkyController
-- writes what this returns to Lighting.

local SkyConfig = require(script.Parent.Parent.Config.Sky)
local WorldLook = require(script.Parent.Parent.Config.WorldLook)

export type Look = SkyConfig.Look
export type Atmosphere = SkyConfig.Atmosphere

local Sky = {}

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
	"diffuse",
}
local COLORS = { "ambient", "outdoorAmbient", "colorShiftTop", "fogColor", "cloudColor", "gradeTint" }

local function lerp(a: number, b: number, t: number): number
	return a + (b - a) * t
end

local function copy(look: Look): Look
	return table.clone(look) :: any
end

local function luminance(c: Color3): number
	return 0.2126 * c.R + 0.7152 * c.G + 0.0722 * c.B
end

-- `toward`'s hue at `from`'s brightness, so a weather's colour never lights up the night.
local function hueOf(from: Color3, toward: Color3): Color3
	local scale = luminance(from) / math.max(luminance(toward), 1e-3)
	return Color3.new(
		math.clamp(toward.R * scale, 0, 1),
		math.clamp(toward.G * scale, 0, 1),
		math.clamp(toward.B * scale, 0, 1)
	)
end

local function blendAir(a: Atmosphere?, b: Atmosphere?, t: number): Atmosphere?
	if a == nil and b == nil then
		return nil
	end
	local from: Atmosphere = a or table.clone(b :: Atmosphere)
	local to: Atmosphere = b or table.clone(a :: Atmosphere)
	if a == nil then
		from.density = 0
	end
	if b == nil then
		to.density = 0
	end
	return {
		density = lerp(from.density, to.density, t),
		offset = lerp(from.offset, to.offset, t),
		haze = lerp(from.haze, to.haze, t),
		glare = lerp(from.glare, to.glare, t),
		color = from.color:Lerp(to.color, t),
		decay = from.decay:Lerp(to.decay, t),
	}
end

function Sky.blend(a: Look, b: Look, t: number): Look
	local out = copy(a) :: any
	for _, key in NUMBERS do
		out[key] = lerp((a :: any)[key], (b :: any)[key], t)
	end
	for _, key in COLORS do
		out[key] = ((a :: any)[key] :: Color3):Lerp((b :: any)[key], t)
	end
	out.atmosphere = blendAir(a.atmosphere, b.atmosphere, t)
	return out
end

-- The keys blended at an hour (0-24), wrapping past midnight.
function Sky.atHour(hour: number): Look
	local keys = SkyConfig.KEYS
	local h = hour % 24
	local count = #keys
	for i = 1, count do
		local from = keys[i]
		local to = keys[i % count + 1]
		local start = from.hour
		local finish = if i == count then to.hour + 24 else to.hour
		if h >= start and h < finish then
			return Sky.blend(from.look, to.look, (h - start) / (finish - start))
		end
	end
	-- before the first key (only if it isn't at 0): between the last and the first, across midnight
	local last, first = keys[count], keys[1]
	local span = first.hour + 24 - last.hour
	return Sky.blend(last.look, first.look, (h + 24 - last.hour) / span)
end

-- A weather state laid over a look, `amount` of the way (0 none, 1 full).
function Sky.withWeather(look: Look, state: string, amount: number): Look
	local weather = SkyConfig.WEATHER[state]
	if weather == nil or amount <= 0 then
		return look
	end
	local out = copy(look) :: any
	local set: { [string]: number } = weather.set or {}
	local scale: { [string]: number } = weather.scale or {}
	local add: { [string]: number } = weather.add or {}
	local hue: { [string]: { color: Color3, amount: number } } = weather.hue or {}
	for key, value in set do
		out[key] = value
	end
	for key, factor in scale do
		local current = out[key]
		if typeof(current) == "Color3" then
			out[key] = Color3.new(current.R * factor, current.G * factor, current.B * factor)
		else
			out[key] = current * factor
		end
	end
	for key, value in add do
		out[key] += value
	end
	for key, turn in hue do
		local current: Color3 = out[key]
		out[key] = current:Lerp(hueOf(current, turn.color), turn.amount)
	end
	if amount >= 1 then
		return out
	end
	return Sky.blend(look, out, amount)
end

-- The forest's air (WorldLook.FOREST_AIR), `forest` of the way in: the street fog thins out over the
-- first half, then a haze of the hour's colour comes up (Lighting's fog and an Atmosphere never
-- show together), and the light opens up.
function Sky.withAir(look: Look, forest: number): Look
	if forest <= 0 then
		return look
	end
	local air = WorldLook.FOREST_AIR
	local thin = math.clamp(forest * 2, 0, 1)
	local haze = math.clamp(forest * 2 - 1, 0, 1)
	local out = copy(look)
	out.fogStart = lerp(look.fogStart, air.fogStart, thin)
	out.fogEnd = look.fogEnd * (air.fogEnd / look.fogEnd) ^ thin
	out.brightness = look.brightness * lerp(1, 1.4, forest)
	out.saturation = look.saturation + 0.3 * forest
	out.sunRays = look.sunRays + (air.sunRays - WorldLook.SUN_RAYS.intensity) * forest
	out.outdoorAmbient = look.outdoorAmbient:Lerp(hueOf(look.outdoorAmbient, air.outdoorAmbient), forest)
	if haze > 0 then
		out.atmosphere = {
			density = air.density * haze,
			offset = air.offset,
			haze = air.haze * haze,
			glare = air.glare * haze,
			color = look.fogColor,
			decay = Color3.new(look.fogColor.R * 0.6, look.fogColor.G * 0.6, look.fogColor.B * 0.6),
		}
	else
		out.atmosphere = nil
	end
	return out
end

-- Down in the Undercroft, `under` of the way: the sky's light goes out (Config/Sky.UNDER).
function Sky.withUnder(look: Look, under: number): Look
	if under <= 0 then
		return look
	end
	local out = copy(look) :: any
	for key, value in SkyConfig.UNDER do
		local current = out[key]
		if typeof(value) == "Color3" then
			out[key] = (current :: Color3):Lerp(value, under)
		else
			out[key] = lerp(current, value :: number, under)
		end
	end
	return out
end

-- Everything at once: the hour, the weather changing from `current` to `nextState` (`blend` of the
-- way), the forest's air and how far underground the camera is.
function Sky.compose(
	hour: number,
	current: string,
	nextState: string,
	blend: number,
	forest: number,
	under: number
): Look
	local base = Sky.atHour(hour)
	local look = Sky.withWeather(base, current, 1)
	if blend > 0 and nextState ~= current then
		look = Sky.blend(look, Sky.withWeather(base, nextState, 1), blend)
	end
	return Sky.withUnder(Sky.withAir(look, forest), under)
end

return table.freeze(Sky)
