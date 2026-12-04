--!strict
-- The sky through the day and the weather (docs/superpowers/specs/2026-12-04-sky-weather-design.md):
-- warm and hazy like the owner's target-look references (docs/references/2026-12-04-target-look):
-- moonlit blue nights, a pink dawn, a warm morning haze, a neutral overcast midday, an amber
-- golden hour, a deep orange dusk going violet. Util/Sky blends the keys by the hour and lays the
-- weather, the forest's air and the Undercroft's dark over them; SkyController writes the result.

export type Atmosphere = {
	density: number,
	offset: number,
	haze: number,
	glare: number,
	color: Color3,
	decay: Color3,
}

export type Look = {
	ambient: Color3,
	outdoorAmbient: Color3,
	colorShiftTop: Color3,
	fogColor: Color3,
	cloudColor: Color3,
	gradeTint: Color3,
	brightness: number,
	exposure: number,
	fogStart: number,
	fogEnd: number,
	cloudCover: number,
	cloudDensity: number,
	saturation: number,
	contrast: number,
	gradeBrightness: number,
	bloom: number,
	sunRays: number,
	specular: number,
	diffuse: number,
	atmosphere: Atmosphere?,
}

-- How a weather state changes a look, at full strength (Util/Sky.withWeather):
--   scale  multiplies a number (or a colour's channels)
--   add    adds to a number
--   set    replaces a number
--   hue    turns a colour toward this one, keeping its brightness (so night stays dark)
export type Weather = {
	scale: { [string]: number }?,
	add: { [string]: number }?,
	set: { [string]: number }?,
	hue: { [string]: { color: Color3, amount: number } }?,
}

local Sky = {}

local rgb = Color3.fromRGB

local function look(t: Look): Look
	return table.freeze(t)
end

local NIGHT = look({
	ambient = rgb(46, 54, 80),
	outdoorAmbient = rgb(88, 104, 146),
	colorShiftTop = rgb(120, 140, 200),
	fogColor = rgb(30, 36, 56),
	cloudColor = rgb(64, 72, 98),
	gradeTint = rgb(190, 205, 255),
	brightness = 1.6,
	exposure = 0.25,
	fogStart = 30,
	fogEnd = 520,
	cloudCover = 0.7,
	cloudDensity = 0.7,
	saturation = -0.35,
	contrast = 0.2,
	gradeBrightness = -0.02,
	bloom = 0.5,
	sunRays = 0,
	specular = 0.35,
	diffuse = 0.7,
})

-- Keyed hours, in order; the day wraps from the last back to the first.
Sky.KEYS = table.freeze({
	{ hour = 0, look = NIGHT },
	{ hour = 4.5, look = NIGHT },
	{ -- first light: violet going pink
		hour = 5.5,
		look = look({
			ambient = rgb(70, 64, 82),
			outdoorAmbient = rgb(130, 118, 140),
			colorShiftTop = rgb(255, 170, 140),
			fogColor = rgb(70, 64, 78),
			cloudColor = rgb(150, 120, 130),
			gradeTint = rgb(240, 215, 225),
			brightness = 1.6,
			exposure = 0.3,
			fogStart = 30,
			fogEnd = 520,
			cloudCover = 0.7,
			cloudDensity = 0.7,
			saturation = -0.25,
			contrast = 0.2,
			gradeBrightness = -0.02,
			bloom = 0.5,
			sunRays = 0.06,
			specular = 0.4,
			diffuse = 0.75,
		}),
	},
	{ -- sunrise
		hour = 6.5,
		look = look({
			ambient = rgb(92, 76, 64),
			outdoorAmbient = rgb(176, 140, 112),
			colorShiftTop = rgb(255, 190, 140),
			fogColor = rgb(150, 124, 104),
			cloudColor = rgb(210, 170, 150),
			gradeTint = rgb(255, 226, 200),
			brightness = 1.8,
			exposure = 0.1,
			fogStart = 35,
			fogEnd = 560,
			cloudCover = 0.66,
			cloudDensity = 0.65,
			saturation = -0.2,
			contrast = 0.22,
			gradeBrightness = -0.03,
			bloom = 0.55,
			sunRays = 0.1,
			specular = 0.4,
			diffuse = 0.8,
		}),
	},
	{ -- a warm morning haze
		hour = 8,
		look = look({
			ambient = rgb(78, 72, 64),
			outdoorAmbient = rgb(150, 140, 124),
			colorShiftTop = rgb(255, 226, 190),
			fogColor = rgb(176, 164, 146),
			cloudColor = rgb(196, 186, 170),
			gradeTint = rgb(255, 240, 222),
			brightness = 2.2,
			exposure = -0.1,
			fogStart = 40,
			fogEnd = 760,
			cloudCover = 0.68,
			cloudDensity = 0.62,
			saturation = -0.22,
			contrast = 0.26,
			gradeBrightness = -0.04,
			bloom = 0.45,
			sunRays = 0.06,
			specular = 0.4,
			diffuse = 0.8,
		}),
	},
	{ -- midday: a neutral, warm overcast, crisp and contrasty, the haze pulled back (ref 4)
		hour = 11,
		look = look({
			ambient = rgb(74, 74, 72),
			outdoorAmbient = rgb(128, 126, 118),
			colorShiftTop = rgb(240, 236, 226),
			fogColor = rgb(150, 146, 134),
			cloudColor = rgb(170, 168, 162),
			gradeTint = rgb(246, 240, 222),
			brightness = 2.4,
			exposure = -0.2,
			fogStart = 70,
			fogEnd = 950,
			cloudCover = 0.8,
			cloudDensity = 0.65,
			saturation = -0.12,
			contrast = 0.32,
			gradeBrightness = -0.04,
			bloom = 0.35,
			sunRays = 0.03,
			specular = 0.4,
			diffuse = 0.8,
		}),
	},
	{
		hour = 14,
		look = look({
			ambient = rgb(76, 74, 70),
			outdoorAmbient = rgb(132, 128, 118),
			colorShiftTop = rgb(246, 236, 220),
			fogColor = rgb(156, 150, 136),
			cloudColor = rgb(176, 170, 160),
			gradeTint = rgb(250, 242, 224),
			brightness = 2.4,
			exposure = -0.2,
			fogStart = 70,
			fogEnd = 950,
			cloudCover = 0.78,
			cloudDensity = 0.65,
			saturation = -0.12,
			contrast = 0.32,
			gradeBrightness = -0.04,
			bloom = 0.38,
			sunRays = 0.04,
			specular = 0.4,
			diffuse = 0.8,
		}),
	},
	{ -- the afternoon turning gold
		hour = 16.5,
		look = look({
			ambient = rgb(86, 74, 60),
			outdoorAmbient = rgb(164, 140, 108),
			colorShiftTop = rgb(255, 206, 150),
			fogColor = rgb(196, 164, 118),
			cloudColor = rgb(220, 186, 140),
			gradeTint = rgb(255, 226, 178),
			brightness = 2.4,
			exposure = -0.08,
			fogStart = 35,
			fogEnd = 620,
			cloudCover = 0.66,
			cloudDensity = 0.6,
			saturation = -0.18,
			contrast = 0.26,
			gradeBrightness = -0.03,
			bloom = 0.55,
			sunRays = 0.12,
			specular = 0.45,
			diffuse = 0.8,
		}),
	},
	{ -- golden hour: the amber, sepia haze of refs 1-3
		hour = 17.75,
		look = look({
			ambient = rgb(96, 72, 50),
			outdoorAmbient = rgb(182, 138, 92),
			colorShiftTop = rgb(255, 180, 110),
			fogColor = rgb(214, 160, 98),
			cloudColor = rgb(236, 180, 120),
			gradeTint = rgb(255, 214, 160),
			brightness = 2.2,
			exposure = 0,
			fogStart = 30,
			fogEnd = 560,
			cloudCover = 0.62,
			cloudDensity = 0.55,
			saturation = -0.12,
			contrast = 0.3,
			gradeBrightness = -0.02,
			bloom = 0.7,
			sunRays = 0.16,
			specular = 0.5,
			diffuse = 0.8,
		}),
	},
	{ -- dusk: deep orange. The sun is down by now, so the ambient carries the light
		hour = 19,
		look = look({
			ambient = rgb(100, 70, 60),
			outdoorAmbient = rgb(180, 124, 104),
			colorShiftTop = rgb(255, 140, 90),
			fogColor = rgb(110, 72, 58),
			cloudColor = rgb(190, 110, 84),
			gradeTint = rgb(255, 200, 170),
			brightness = 1.5,
			exposure = 0.25,
			fogStart = 30,
			fogEnd = 520,
			cloudCover = 0.66,
			cloudDensity = 0.6,
			saturation = -0.15,
			contrast = 0.28,
			gradeBrightness = -0.02,
			bloom = 0.65,
			sunRays = 0.1,
			specular = 0.45,
			diffuse = 0.75,
		}),
	},
	{ -- twilight going violet
		hour = 20.25,
		look = look({
			ambient = rgb(66, 62, 86),
			outdoorAmbient = rgb(130, 118, 160),
			colorShiftTop = rgb(170, 140, 200),
			fogColor = rgb(44, 42, 62),
			cloudColor = rgb(80, 66, 90),
			gradeTint = rgb(220, 210, 245),
			brightness = 1.4,
			exposure = 0.35,
			fogStart = 30,
			fogEnd = 500,
			cloudCover = 0.68,
			cloudDensity = 0.65,
			saturation = -0.25,
			contrast = 0.24,
			gradeBrightness = -0.02,
			bloom = 0.55,
			sunRays = 0.02,
			specular = 0.38,
			diffuse = 0.72,
		}),
	},
	{ hour = 22, look = NIGHT },
} :: { { hour: number, look: Look } })

-- The hazy sky (assets/textures/build_haze_sky.py): pale and neutral so each hour's grade colours it
-- (amber at golden hour, grey at noon); the stock blue skybox turned teal under the warm grade.
Sky.SKYBOX = table.freeze({
	Bk = "rbxassetid://111799021298151",
	Dn = "rbxassetid://91918656566752",
	Ft = "rbxassetid://79589830531373",
	Lf = "rbxassetid://94767681957075",
	Rt = "rbxassetid://135837081028034",
	Up = "rbxassetid://133583988117561",
})

Sky.STATES = table.freeze({ "Clear", "Overcast", "Rain", "Storm", "Fog", "Dust", "Ash", "Fallout" })

Sky.WEATHER = table.freeze({
	Clear = { set = { cloudCover = 0.62 }, scale = { sunRays = 1.4 } },
	Overcast = {
		set = { cloudCover = 0.92, cloudDensity = 1 },
		scale = { brightness = 0.82, sunRays = 0.2 },
		add = { saturation = -0.08 },
		hue = {
			fogColor = { color = rgb(150, 152, 154), amount = 0.5 },
			gradeTint = { color = rgb(240, 242, 246), amount = 0.5 },
		},
	},
	Rain = {
		set = { cloudCover = 0.97, cloudDensity = 1 },
		scale = { brightness = 0.65, fogEnd = 0.6, fogStart = 0.5, sunRays = 0, bloom = 0.8, fogColor = 0.8 },
		add = { saturation = -0.12, specular = 0.5, exposure = -0.1 },
		hue = {
			fogColor = { color = rgb(110, 116, 122), amount = 0.6 },
			cloudColor = { color = rgb(90, 94, 100), amount = 0.6 },
			gradeTint = { color = rgb(225, 232, 245), amount = 0.5 },
		},
	},
	Storm = {
		set = { cloudCover = 1, cloudDensity = 1 },
		scale = {
			brightness = 0.45,
			fogEnd = 0.5,
			fogStart = 0.4,
			sunRays = 0,
			bloom = 0.8,
			fogColor = 0.6,
			cloudColor = 0.6,
		},
		add = { saturation = -0.15, specular = 0.6, exposure = -0.2, contrast = 0.06 },
		hue = {
			fogColor = { color = rgb(70, 76, 84), amount = 0.7 },
			cloudColor = { color = rgb(50, 54, 60), amount = 0.75 },
			gradeTint = { color = rgb(215, 225, 245), amount = 0.55 },
		},
	},
	Fog = {
		set = { cloudCover = 0.9 },
		scale = { fogEnd = 0.32, fogStart = 0.2, brightness = 0.85, sunRays = 0.3 },
		add = { saturation = -0.1 },
		hue = { fogColor = { color = rgb(170, 172, 170), amount = 0.5 } },
	},
	Dust = { -- the amber haze of refs 1-2
		scale = { fogEnd = 0.45, fogStart = 0.4, sunRays = 1.6, bloom = 1.3 },
		add = { contrast = 0.04 },
		hue = {
			fogColor = { color = rgb(200, 150, 90), amount = 0.65 },
			gradeTint = { color = rgb(255, 212, 150), amount = 0.6 },
			cloudColor = { color = rgb(210, 160, 110), amount = 0.5 },
		},
	},
	Ash = {
		set = { cloudCover = 0.95 },
		scale = { fogEnd = 0.55, brightness = 0.75, sunRays = 0.4 },
		add = { saturation = -0.3 },
		hue = {
			fogColor = { color = rgb(128, 124, 120), amount = 0.6 },
			gradeTint = { color = rgb(235, 232, 228), amount = 0.5 },
			cloudColor = { color = rgb(110, 106, 102), amount = 0.6 },
		},
	},
	Fallout = { -- rare: a sickly green-yellow sky, and the air outdoors one level hotter
		set = { cloudCover = 0.9 },
		scale = { fogEnd = 0.5, brightness = 0.8, bloom = 1.2, sunRays = 0.5 },
		add = { saturation = -0.1 },
		hue = {
			fogColor = { color = rgb(150, 168, 92), amount = 0.6 },
			gradeTint = { color = rgb(226, 248, 170), amount = 0.55 },
			cloudColor = { color = rgb(140, 156, 96), amount = 0.55 },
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
Sky.UNDER = table.freeze({
	ambient = rgb(10, 8, 6),
	outdoorAmbient = rgb(8, 6, 5),
	brightness = 0.15,
	exposure = -0.9,
	diffuse = 0.05,
	specular = 0.1,
	-- the station's own air and grade, whatever the hour or the weather up top: a warm dark haze
	-- down the tunnels, the lamps glowing, no sun
	fogColor = rgb(14, 11, 9),
	fogStart = 40,
	fogEnd = 420,
	gradeTint = rgb(242, 234, 222),
	saturation = -0.2,
	contrast = 0.26,
	gradeBrightness = -0.02,
	bloom = 0.5,
	sunRays = 0,
})

return table.freeze(Sky)
