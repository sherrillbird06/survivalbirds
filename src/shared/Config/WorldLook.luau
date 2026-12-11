--!strict
-- The world's light and ground: a cold blue dusk under heavy broken cloud (the user's
-- reference of a white house going under ivy), haze that thins buildings to blue down a street,
-- paved city districts with overgrown lots, darker desaturated grass, and the density of
-- planting and street furniture. MapService applies the light when the map is built; Ground
-- reads the paving and City the street.

local WorldLook = {}

WorldLook.LIGHTING = table.freeze({
	brightness = 1.9,
	ambient = Color3.fromRGB(54, 60, 76),
	outdoorAmbient = Color3.fromRGB(116, 128, 156),
	colorShiftTop = Color3.fromRGB(176, 194, 255), -- cool sunlight
	exposure = -0.15,
	diffuseScale = 0.8,
	specularScale = 0.4,
	latitude = 28, -- a lower sun: longer shadows
	shadowSoftness = 0.5,
})

WorldLook.FOG = table.freeze({
	start = 40,
	finish = 640, -- nothing is visible past this, which also hides streaming
	color = Color3.fromRGB(112, 126, 150), -- the sky's horizon colour
	nightColor = Color3.fromRGB(7, 8, 12),
	dawn = { from = 5, to = 7 }, -- fog brightens over these hours
	dusk = { from = 18, to = 20 }, -- and darkens over these
	updateSeconds = 2,
	stars = 1500,
})

-- Broken cloud over the engine's own sky (Terrain.Clouds).
WorldLook.CLOUDS = table.freeze({
	cover = 0.74,
	density = 0.9,
	color = Color3.fromRGB(150, 158, 178),
})

WorldLook.GRADE = table.freeze({
	saturation = -0.4,
	contrast = 0.24,
	brightness = -0.04,
	tint = Color3.fromRGB(206, 220, 250),
})

WorldLook.BLOOM = table.freeze({ intensity = 0.4, size = 28, threshold = 1.3 })

-- The forest's air (Util/Sky.withAir, written by SkyController on the client): clearer and warmer than the streets, the sun
-- coming through a haze instead of the city's grey wall of fog. Crossing over, the fog thins to
-- `fogEnd` first, then the haze comes up (Lighting's fog and an Atmosphere never show together).
WorldLook.FOREST_AIR = table.freeze({
	styles = { Forest = true },
	fogStart = 200,
	fogEnd = 6000,
	density = 0.32,
	offset = 0.12,
	haze = 1.6,
	glare = 0.25,
	color = Color3.fromRGB(198, 204, 202),
	decay = Color3.fromRGB(112, 118, 104),
	brightness = 3.2,
	outdoorAmbient = Color3.fromRGB(134, 136, 124),
	sunRays = 0.08,
	saturation = -0.04,
	seconds = 3, -- across the whole change
})
WorldLook.SUN_RAYS = table.freeze({ intensity = 0.03, spread = 0.6 })

WorldLook.TERRAIN_COLORS = table.freeze({
	[Enum.Material.Grass] = Color3.fromRGB(74, 84, 54),
	-- the forest floor: AG_ForestFloor carries the colour, so this only takes the edge off it
	[Enum.Material.Mud] = Color3.fromRGB(226, 220, 208),
	[Enum.Material.Rock] = Color3.fromRGB(94, 92, 84),
	-- AG_PavedSlab and AG_RoadWorn carry their own colour (GROUND_VARIANTS): left untinted
	[Enum.Material.Pavement] = Color3.fromRGB(255, 255, 255),
	[Enum.Material.Asphalt] = Color3.fromRGB(255, 255, 255),
	[Enum.Material.Concrete] = Color3.fromRGB(122, 120, 114),
} :: { [Enum.Material]: Color3 })

-- Ground material by district style; a style not listed keeps its grass.
WorldLook.PAVED = table.freeze({
	Downtown = Enum.Material.Pavement,
	Financial = Enum.Material.Pavement,
	Hospital = Enum.Material.Pavement,
	Contested = Enum.Material.Pavement,
	Industrial = Enum.Material.Asphalt,
	Port = Enum.Material.Asphalt,
	RailYard = Enum.Material.Asphalt,
} :: { [string]: Enum.Material })

-- The weathered MaterialVariant each ground material wears (MapService's applyLook sets them as
-- MaterialService's base overrides, so they reach Terrain and any part of that material that has
-- no variant of its own): old plaza slabs, yard asphalt, the forest floor.
WorldLook.GROUND_VARIANTS = table.freeze({
	[Enum.Material.Pavement] = "AG_PavedSlab",
	[Enum.Material.Asphalt] = "AG_RoadWorn",
	[Enum.Material.Mud] = "AG_ForestFloor",
} :: { [Enum.Material]: string })

-- Overgrown lots left in the paving: one per this many square studs, this big.
WorldLook.LOT_AREA = 40000

-- Greenery and street furniture through the city blocks (MapService/City).
WorldLook.STREET = table.freeze({
	sidewalkTop = 1.1, -- studs above the ground, half a stud of kerb over the road
	sidewalkPiece = 400, -- longest sidewalk part
	treeSpacing = 96, -- street trees along the south and east kerbs
	treeChance = 0.6,
	yardTrees = 2, -- per block, times the district's overgrowth
	yardGrass = 8, -- clumps per block, times the overgrowth
	crosswalkChance = 0.55,
	signalChance = 0.55, -- per intersection
	hydrantChance = 0.3, -- per block
	trashChance = 0.6,
	poleChance = 0.5,
})
WorldLook.LOT_SIZE = table.freeze({ min = 40, max = 120 })

-- Terrain grass (Terrain.Decoration) and the wind that sways it, drifts smoke and blows leaves.
WorldLook.GRASS_LENGTH = 0.8
WorldLook.WIND = Vector3.new(6, 0, 3)

return table.freeze(WorldLook)
