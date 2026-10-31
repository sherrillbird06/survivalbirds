--!strict
-- The world's light and ground (M10b): overcast with soft shadows and thick fog,
-- paved city districts with overgrown lots, darker desaturated grass, and the
-- density of planting and street furniture. MapService applies the light when the
-- map is built; Ground reads the paving and City the street.

local WorldLook = {}

WorldLook.LIGHTING = table.freeze({
	brightness = 3.2,
	ambient = Color3.fromRGB(70, 72, 74),
	outdoorAmbient = Color3.fromRGB(150, 152, 152),
	diffuseScale = 0.8,
	specularScale = 0.4,
	latitude = 28, -- a lower sun: longer shadows
	shadowSoftness = 0.5,
})

WorldLook.ATMOSPHERE = table.freeze({
	density = 0.6,
	offset = 0.2,
	haze = 3.2,
	glare = 0,
	color = Color3.fromRGB(200, 202, 200),
	decay = Color3.fromRGB(168, 170, 168),
})

WorldLook.CLOUDS = table.freeze({
	cover = 0.9,
	density = 0.6,
	color = Color3.fromRGB(205, 207, 207),
})

WorldLook.GRADE = table.freeze({
	saturation = -0.2,
	contrast = 0.08,
	brightness = 0.02,
	tint = Color3.fromRGB(248, 247, 244),
})

WorldLook.BLOOM = table.freeze({ intensity = 0.25, size = 24, threshold = 1.6 })
WorldLook.SUN_RAYS = table.freeze({ intensity = 0.03, spread = 0.6 })

WorldLook.TERRAIN_COLORS = table.freeze({
	[Enum.Material.Grass] = Color3.fromRGB(74, 84, 54),
	[Enum.Material.Pavement] = Color3.fromRGB(112, 112, 108),
	[Enum.Material.Concrete] = Color3.fromRGB(122, 120, 114),
} :: { [Enum.Material]: Color3 })

-- Ground material by district style; a style not listed keeps its grass.
WorldLook.PAVED = table.freeze({
	Downtown = Enum.Material.Pavement,
	Financial = Enum.Material.Pavement,
	Hospital = Enum.Material.Pavement,
	Contested = Enum.Material.Pavement,
	Industrial = Enum.Material.Concrete,
	Port = Enum.Material.Concrete,
	RailYard = Enum.Material.Concrete,
} :: { [string]: Enum.Material })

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

return table.freeze(WorldLook)
