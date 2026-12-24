--!strict
-- The light through the day. Two skies, Clear and Overcast, each keyed by the clock hour; Util/Sky
-- eases between the keys, mixes the two by how overcast it is (Util/DayCycle), lays the weather's
-- offsets and the Undercroft's dark over them, and SkyController writes the result every frame.
-- Colours are Vector3, 0-255. The look: neutral to warm by day, blue only at blue hour and night,
-- and muted even there. Nothing adapts like an eye does: each key sets its own exposure.
--
-- When tuning a key: ambient stays under outdoorAmbient in every channel; diffuse fills the shade
-- from the skybox, so raising it means lowering the ambients; no tint channel goes under 230; air
-- density stays at 0.4 or less by night (NIGHT_AIR holds the weather to it as well).

export type Look = {
	brightness: number,
	exposure: number,
	shift: Vector3, -- ColorShift_Top: the sun's (or moon's) colour
	outdoorAmbient: Vector3,
	ambient: Vector3,
	diffuse: number,
	specular: number,
	shadowSoftness: number,
	airDensity: number,
	airOffset: number,
	airHaze: number,
	airGlare: number,
	airColor: Vector3,
	airDecay: Vector3,
	cloudCover: number,
	cloudDensity: number,
	cloudColor: Vector3,
	saturation: number,
	contrast: number,
	gradeBrightness: number,
	tint: Vector3,
	bloom: number,
	bloomSize: number,
	bloomThreshold: number,
	sunRays: number,
	disc: number, -- the sun's and moon's size: 1 on a clear day, 0 hidden by cloud
	-- classic fog, only underground: an Atmosphere turns it off, and there's none down there
	fogColor: Vector3,
	fogStart: number,
	fogEnd: number,
}

export type Key = { hour: number, look: Look }

-- How a weather state changes a look, at full strength (Util/Sky.withWeather):
--   overcast  the least overcast the sky may be under it, 0 to 1
--   scale     multiplies a number or a colour
--   add       adds to a number
--   hue       turns a colour toward this one, keeping its brightness (so night stays dark)
export type Weather = {
	overcast: number?,
	scale: { [string]: number }?,
	add: { [string]: number }?,
	hue: { [string]: { color: Vector3, amount: number } }?,
}

local Sky = {}

local rgb = Color3.fromRGB
local v = Vector3.new

local BASE = {
	specular = 1,
	shadowSoftness = 0.3,
	airOffset = 0.1,
	airGlare = 0,
	contrast = 0.06,
	gradeBrightness = 0,
	bloom = 0.25,
	bloomSize = 24,
	bloomThreshold = 1.2,
	sunRays = 0,
	disc = 1,
	fogColor = v(14, 11, 9),
	fogStart = 0,
	fogEnd = 100000,
}

-- A look over BASE, or over `from`.
local function look(t: { [string]: any }, from: Look?): Look
	local made: { [string]: any } = table.clone((from or BASE) :: any)
	for key, value in t do
		made[key] = value
	end
	return table.freeze(made) :: any
end

local DAWN = look({
	brightness = 1.2,
	exposure = 0.95,
	shift = v(217, 199, 176),
	outdoorAmbient = v(102, 105, 109),
	ambient = v(24, 26, 30),
	diffuse = 0.6,
	airDensity = 0.3,
	airHaze = 0, -- the sky pictures are hazed at the horizon already; any more here is a brown band there
	airColor = v(176, 164, 156),
	airDecay = v(168, 132, 108),
	cloudCover = 0.45,
	cloudDensity = 0.15,
	cloudColor = v(172, 152, 160),
	saturation = -0.12,
	tint = v(248, 244, 240),
	disc = 0.8,
	contrast = 0.02,
})
local DAWN_OVERCAST = look({
	brightness = 1,
	airDensity = 0.33,
	airHaze = 2.8,
	airColor = v(142, 143, 145),
	airDecay = v(112, 112, 114),
	cloudCover = 0.95,
	cloudDensity = 0.45,
	cloudColor = v(152, 132, 146),
	disc = 0,
}, DAWN)

local CLEAR_NOON = look({
	brightness = 2.6,
	exposure = -0.25,
	shift = v(255, 240, 225),
	outdoorAmbient = v(128, 126, 120),
	ambient = v(30, 30, 28),
	diffuse = 0.5,
	shadowSoftness = 0.25,
	airDensity = 0.28,
	airHaze = 0, -- the sky pictures are hazed at the horizon already; any more here is a brown band there
	airColor = v(190, 186, 176),
	airDecay = v(150, 146, 136),
	cloudCover = 0.35,
	cloudDensity = 0.1,
	cloudColor = v(226, 222, 214),
	saturation = -0.1,
	tint = v(255, 250, 242),
	sunRays = 0.02,
	contrast = 0.04,
})
local OVERCAST = look({
	brightness = 1.4,
	exposure = 0,
	shift = v(184, 178, 164),
	outdoorAmbient = v(140, 136, 126),
	ambient = v(36, 35, 32),
	diffuse = 0.8,
	shadowSoftness = 0.35,
	airDensity = 0.34,
	airHaze = 1.6,
	airColor = v(164, 156, 138),
	airDecay = v(130, 124, 112),
	cloudCover = 0.9,
	cloudDensity = 0.3,
	cloudColor = v(180, 176, 168),
	saturation = -0.15,
	tint = v(252, 248, 240),
	disc = 0,
})

local GOLDEN = look({
	brightness = 1.9,
	exposure = 0.45,
	shift = v(232, 168, 96),
	outdoorAmbient = v(120, 104, 86),
	ambient = v(30, 25, 20),
	diffuse = 0.6,
	airDensity = 0.3,
	airHaze = 0, -- the sky pictures are hazed at the horizon already; any more here is a brown band there
	airGlare = 0.1,
	airColor = v(184, 156, 116),
	airDecay = v(136, 112, 84),
	cloudCover = 0.35,
	cloudDensity = 0.1,
	cloudColor = v(232, 200, 160),
	saturation = -0.05,
	tint = v(255, 244, 230),
	bloom = 0.4,
	sunRays = 0.05,
})
-- the end of a grey day: the overcast light going down, barely warmer
local OVERCAST_EVENING = look({
	brightness = 1.1,
	exposure = 0.35,
	outdoorAmbient = v(118, 113, 104),
	ambient = v(30, 29, 26),
	airColor = v(146, 138, 122),
	airDecay = v(116, 109, 97),
	cloudColor = v(156, 150, 140),
}, OVERCAST)

local BLUE = look({
	brightness = 0.6,
	exposure = 1.5,
	shift = v(180, 176, 172),
	outdoorAmbient = v(78, 80, 90),
	ambient = v(18, 19, 22),
	diffuse = 0.5,
	airDensity = 0.32,
	airHaze = 2.6,
	airColor = v(90, 96, 112),
	airDecay = v(74, 78, 90),
	cloudCover = 0.35,
	cloudDensity = 0.1,
	cloudColor = v(108, 110, 120),
	saturation = -0.2,
	tint = v(244, 244, 250),
	disc = 0.6,
	contrast = 0,
})
local BLUE_OVERCAST = look({
	brightness = 0.5,
	cloudCover = 0.9,
	cloudDensity = 0.3,
	cloudColor = v(92, 93, 99),
	disc = 0,
}, BLUE)

local NIGHT = look({
	brightness = 1.6,
	exposure = 0.95,
	shift = v(150, 162, 186),
	outdoorAmbient = v(74, 77, 86),
	ambient = v(14, 15, 18),
	diffuse = 0.3,
	airDensity = 0.3,
	airHaze = 2.2,
	airColor = v(78, 85, 98),
	airDecay = v(30, 34, 42),
	cloudCover = 0.35,
	cloudDensity = 0.1,
	cloudColor = v(52, 56, 64),
	saturation = -0.3,
	tint = v(236, 240, 250),
	disc = 0.8,
	contrast = 0,
})
local DEEP_NIGHT = look({
	brightness = 0.7,
	exposure = 1,
	shift = v(140, 145, 155),
	outdoorAmbient = v(66, 69, 76),
	ambient = v(12, 12, 15),
	diffuse = 0.25,
	shadowSoftness = 0.35,
	airDensity = 0.32,
	airHaze = 3,
	airColor = v(54, 58, 65),
	airDecay = v(26, 28, 33),
	cloudCover = 0.9,
	cloudDensity = 0.3,
	cloudColor = v(40, 42, 46),
	saturation = -0.35,
	tint = v(240, 240, 246),
	disc = 0,
	contrast = 0,
})

-- The engine lights the world from the moon instead of the sun once the sun is about 17.5 degrees
-- down (19.33 and 4.67 on the clock), and the shadows turn round in one frame. The light is at its
-- lowest and has no colour of its own just then, so the turn doesn't show.
local SWITCH = { brightness = 0.12, shift = v(170, 170, 170), outdoorAmbient = v(66, 68, 77) }
local MOON_SWITCH = look(SWITCH, BLUE)
local MOON_SWITCH_OVERCAST = look(SWITCH, BLUE_OVERCAST)
Sky.MOON_SWITCH = table.freeze({ dusk = 19.33, dawn = 4.67 })

-- Keyed hours, in order; the day wraps from the last back to the first.
Sky.KEYS = table.freeze({
	Clear = table.freeze({
		{ hour = 0, look = NIGHT },
		{ hour = 3.4, look = NIGHT },
		{ hour = Sky.MOON_SWITCH.dawn, look = MOON_SWITCH },
		{ hour = 5.3, look = BLUE },
		{ hour = 6.2, look = DAWN },
		{ hour = 8.5, look = CLEAR_NOON },
		{ hour = 15.2, look = CLEAR_NOON },
		{ hour = 17.2, look = GOLDEN },
		{ hour = 17.7, look = GOLDEN },
		{ hour = 18.7, look = BLUE },
		{ hour = Sky.MOON_SWITCH.dusk, look = MOON_SWITCH },
		{ hour = 20.6, look = NIGHT },
	}),
	Overcast = table.freeze({
		{ hour = 0, look = DEEP_NIGHT },
		{ hour = 3.4, look = DEEP_NIGHT },
		{ hour = Sky.MOON_SWITCH.dawn, look = MOON_SWITCH_OVERCAST },
		{ hour = 5.3, look = BLUE_OVERCAST },
		{ hour = 6.2, look = DAWN_OVERCAST },
		{ hour = 8.5, look = OVERCAST },
		{ hour = 15.2, look = OVERCAST },
		{ hour = 17.4, look = OVERCAST_EVENING },
		{ hour = 18.7, look = BLUE_OVERCAST },
		{ hour = Sky.MOON_SWITCH.dusk, look = MOON_SWITCH_OVERCAST },
		{ hour = 20.6, look = DEEP_NIGHT },
	}),
}) :: { Clear: { Key }, Overcast: { Key } }

-- The most air there may be with the sun this far down, whatever the weather.
Sky.NIGHT_AIR = table.freeze({ density = 0.4, below = -6 })

Sky.STARS = 1500 -- on a clear night; none under cloud
Sky.SUN_SIZE = 12
Sky.MOON_SIZE = 9
Sky.RAYS_SPREAD = 0.6

-- The sky (assets/textures/build_haze_sky.py): broken cloud over a muted blue that pales and warms toward
-- the horizon. Clear hours show it through thin air; the clouds that move thicken it when it is overcast.
Sky.SKYBOX = table.freeze({
	Bk = "rbxassetid://111799021298151",
	Dn = "rbxassetid://91918656566752",
	Ft = "rbxassetid://79589830531373",
	Lf = "rbxassetid://135837081028034", -- the engine shows Lf at +X and Rt at -X
	Rt = "rbxassetid://94767681957075",
	Up = "rbxassetid://133583988117561",
})

Sky.STATES = table.freeze({ "Clear", "Overcast", "Rain", "Storm", "Fog", "Dust", "Ash", "Fallout" })

-- The weather's offsets, on top of the hour. Clear and Overcast here mean no weather: how cloudy it is
-- comes from the day's sky.
Sky.WEATHER = table.freeze({
	Clear = {},
	Overcast = {},
	Rain = {
		overcast = 1,
		scale = { brightness = 0.8, sunRays = 0 },
		add = { saturation = -0.05, airDensity = 0.04 },
		hue = {
			airColor = { color = v(124, 126, 126), amount = 0.5 },
			cloudColor = { color = v(120, 121, 122), amount = 0.5 },
		},
	},
	Storm = {
		overcast = 1,
		scale = { brightness = 0.55, outdoorAmbient = 0.85, cloudColor = 0.65, airColor = 0.8, sunRays = 0 },
		add = { saturation = -0.07, airDensity = 0.05, cloudDensity = 0.3 },
		hue = {
			airColor = { color = v(106, 110, 112), amount = 0.6 },
			cloudColor = { color = v(90, 92, 94), amount = 0.6 },
		},
	},
	Fog = {
		overcast = 1,
		scale = { brightness = 0.85, sunRays = 0 },
		add = { saturation = -0.05, airDensity = 0.14, airHaze = 1.2 },
	},
	Dust = {
		overcast = 0.4,
		add = { airDensity = 0.08, airHaze = 1 },
		hue = {
			airColor = { color = v(196, 156, 104), amount = 0.6 },
			cloudColor = { color = v(200, 164, 120), amount = 0.5 },
			tint = { color = v(255, 240, 216), amount = 0.4 },
		},
	},
	Ash = {
		overcast = 1,
		scale = { brightness = 0.75, sunRays = 0 },
		add = { saturation = -0.15, airDensity = 0.06 },
		hue = {
			airColor = { color = v(128, 124, 120), amount = 0.6 },
			cloudColor = { color = v(110, 106, 102), amount = 0.6 },
		},
	},
	Fallout = { -- rare: a sickly green-yellow sky, and the air outdoors one level hotter
		overcast = 0.9,
		scale = { brightness = 0.85, sunRays = 0 },
		add = { saturation = -0.05, airDensity = 0.08, airHaze = 0.8 },
		hue = {
			airColor = { color = v(150, 164, 96), amount = 0.6 },
			cloudColor = { color = v(140, 154, 100), amount = 0.55 },
			tint = { color = v(244, 255, 226), amount = 0.8 },
		},
	},
} :: { [string]: Weather })

-- When the weather changes (Util/Weather). Time is cut into FRAME-second frames; each frame has
-- one change somewhere in [firstChange, firstChange + spread), so a state holds between
-- FRAME - spread and FRAME + spread seconds (6-14 minutes) and every place agrees, with no state
-- kept anywhere. The last `blend` seconds of a state fade into the next.
Sky.SCHEDULE = table.freeze({
	frame = 600,
	firstChange = 180,
	spread = 240,
	blend = 60,
	seed = 20261204,
	-- how often each state comes up; fallout never twice in a row
	weights = table.freeze({
		Clear = 4,
		Overcast = 3,
		Rain = 2,
		Storm = 1,
		Fog = 1.5,
		Dust = 1.5,
		Ash = 0.8,
		Fallout = 1.1,
	}) :: { [string]: number },
	-- lightning in a storm: up to this many strikes in each 10 s slot
	strikesPerSlot = 2,
	strikeChance = 0.55, -- that a slot has any
})

-- What falls and blows in each state at full strength, 0 to 1 (Util/Weather.amounts blends them;
-- WeatherController scales the particles and the loops by them).
export type Effects = { rain: number, ash: number, dust: number, motes: number, wind: number }

local function effects(
	t: { rain: number?, ash: number?, dust: number?, motes: number?, wind: number? }
): Effects
	return table.freeze({
		rain = t.rain or 0,
		ash = t.ash or 0,
		dust = t.dust or 0,
		motes = t.motes or 0,
		wind = t.wind or 0,
	})
end

Sky.EFFECTS = table.freeze({
	Clear = effects({ wind = 0.12 }),
	Overcast = effects({ wind = 0.3 }),
	Rain = effects({ rain = 0.65, wind = 0.3 }),
	Storm = effects({ rain = 1, wind = 0.85 }),
	Fog = effects({ wind = 0.05 }),
	Dust = effects({ dust = 1, wind = 0.9 }),
	Ash = effects({ ash = 1, wind = 0.2 }),
	Fallout = effects({ motes = 1, ash = 0.2, wind = 0.25 }),
}) :: { [string]: Effects }

-- Seconds before a fallout that the siren sounds and your wrist comes up to the Geiger counter.
Sky.FALLOUT_WARNING = 60

-- The weather's particles (WeatherController). They ride invisible parts that follow the camera:
-- a grid high above it (rain and ash fall from it) and one round it (dust and motes drift through
-- it). Textures from assets/textures/build_weather_particles.py. `rate` is per second at
-- full strength; `drift` is how hard the wind pushes them, in studs/s² at full wind.
export type Particle = {
	carrier: "High" | "Round",
	texture: string,
	rate: number,
	lifetime: NumberRange,
	speed: NumberRange,
	size: NumberRange,
	color: Color3,
	transparency: number,
	lightEmission: number,
	lightInfluence: number,
	fall: number, -- downward acceleration, studs/s²
	drift: number,
	streak: boolean?, -- turned along its motion, so rain slants with the wind
	spin: NumberRange?,
	spread: Vector2, -- degrees either side of the way it's sent (down from the high carrier, downwind
	-- through the round one)
	-- from the high carrier: "cell" falls from any cell open to the sky and lands within the eaves;
	-- "neighbours" drifts further, so it falls only from cells whose neighbours are open too
	shelter: ("cell" | "neighbours")?,
}

local function particle(t: Particle): Particle
	return table.freeze(t)
end

Sky.PARTICLES = table.freeze({
	high = 24, -- the high carrier's height above the camera
	-- the high carrier is a grid of cells, each off while there's a roof over any corner or its
	-- middle, so rain still falls just past the edge of the roof you're standing under but never
	-- under it
	cells = 8, -- a side
	cellSize = 10, -- studs
	eye = 6, -- the camera's height above the ground, near enough
	eaves = 4, -- studs rain may blow in under the edge of a roof
	roundSize = Vector3.new(90, 24, 90),
	wind = Vector3.new(1, 0, 0.45).Unit, -- the way the wind blows
	emitters = table.freeze({
		Rain = particle({
			carrier = "High",
			shelter = "cell",
			texture = "rbxassetid://84976966764771",
			rate = 1500,
			lifetime = NumberRange.new(0.5, 0.6),
			speed = NumberRange.new(70, 85),
			size = NumberRange.new(2.6, 3.4),
			color = rgb(200, 206, 214),
			transparency = 0.45,
			lightEmission = 0,
			lightInfluence = 1,
			fall = 20,
			drift = 28,
			streak = true,
			spread = Vector2.new(2, 2),
		}),
		Ash = particle({
			carrier = "High",
			shelter = "neighbours",
			texture = "rbxassetid://125808267301349",
			rate = 70,
			lifetime = NumberRange.new(9, 12),
			speed = NumberRange.new(2.5, 4),
			size = NumberRange.new(0.12, 0.26),
			color = rgb(128, 124, 118), -- grey, not white: paler read as snow
			transparency = 0.15,
			lightEmission = 0,
			lightInfluence = 1,
			fall = 0.3,
			drift = 0.15, -- it lands within a cell (WeatherGrid.reach), so never under a roof
			spin = NumberRange.new(-90, 90),
			spread = Vector2.new(6, 6),
		}),
		Dust = particle({
			carrier = "Round",
			texture = "rbxassetid://112674637548076",
			rate = 26,
			lifetime = NumberRange.new(5, 7),
			speed = NumberRange.new(10, 16),
			size = NumberRange.new(10, 18),
			color = rgb(196, 156, 108),
			transparency = 0.72,
			lightEmission = 0,
			lightInfluence = 1,
			fall = 0,
			drift = 4,
			spin = NumberRange.new(-12, 12),
			spread = Vector2.new(10, 6),
		}),
		Motes = particle({
			carrier = "Round",
			texture = "rbxassetid://137681573267871",
			rate = 45,
			lifetime = NumberRange.new(6, 9),
			speed = NumberRange.new(0.3, 1.2),
			size = NumberRange.new(0.12, 0.24),
			color = rgb(196, 222, 120),
			transparency = 0.2,
			lightEmission = 0.7,
			lightInfluence = 0.3,
			fall = 0.15,
			drift = 0.8,
			spread = Vector2.new(180, 180),
		}),
	}) :: { [string]: Particle },
})

-- Down in the Undercroft (UndergroundController): the sky's light goes out, like Metro's stations.
-- Fixed, whatever the hour or the weather up top: a warm dark haze down the tunnels, the lamps
-- glowing, no sun.
Sky.UNDER = look({
	ambient = v(10, 8, 6),
	outdoorAmbient = v(8, 6, 5),
	shift = v(240, 236, 226),
	brightness = 0.15,
	exposure = -0.9,
	diffuse = 0.05,
	specular = 0.1,
	shadowSoftness = 0.5,
	airDensity = 0,
	airOffset = 0,
	airHaze = 0,
	airColor = v(14, 11, 9),
	airDecay = v(14, 11, 9),
	cloudCover = 0.8,
	cloudDensity = 0.65,
	cloudColor = v(170, 168, 162),
	fogColor = v(14, 11, 9),
	fogStart = 40,
	fogEnd = 420,
	tint = v(242, 234, 222),
	saturation = -0.2,
	contrast = 0.26,
	gradeBrightness = -0.02,
	bloom = 0.5,
	bloomSize = 28,
	bloomThreshold = 1.3,
})
Sky.UNDER_HOUR = 12 -- the clock the Undercroft's own place stays at

return table.freeze(Sky)
