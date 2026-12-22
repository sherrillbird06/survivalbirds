--!strict
-- The world's ground: paved city districts with overgrown lots, darker desaturated grass, and the
-- density of planting and street furniture. MapService sets the ground materials, Ground reads the
-- paving and City the street. The light is Config/Sky's.

local WorldLook = {}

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
