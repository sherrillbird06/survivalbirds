--!strict
-- Dense ground cover grown on the client round the player (FoliageController): ferns, grass,
-- wildflowers and undershrubs from ReplicatedStorage.Assets.Groundcover, the density of a real
-- forest floor, which the server could never hold map-wide. Deterministic per cell, so everyone
-- sees the same plants in the same places; recycled as you move, so the cost is the same anywhere.

local Foliage = {}

Foliage.CELL = 24 -- studs per cell
Foliage.RADIUS = 6 -- cells each way round the camera (about 150 studs)
Foliage.BUDGET_PER_FRAME = 2 -- cells filled per frame while moving (3 hitched on arrival)
Foliage.SEED = 61
Foliage.SAMPLES = 64 -- spots tried per cell (a biome's perCell is the most that grow)

-- `kit` is the ReplicatedStorage.Assets folder the plant comes from (Groundcover when nil).
export type Entry = { name: string, weight: number, scale: { number }, kit: string? }
export type Biome = { perCell: number, plants: { Entry } }

local function biome(perCell: number, plants: { Entry }): Biome
	return table.freeze({ perCell = perCell, plants = table.freeze(plants) })
end

-- What grows on each terrain material. Materials not listed stay bare (roads, paving, rock).
Foliage.BIOMES = table.freeze({
	-- the forest floor (Mud with AG_ForestFloor): ferns and undershrubs, flowers where light gets in
	Mud = biome(46, {
		{ name = "FernA", weight = 6, scale = { 0.8, 1.3 } },
		{ name = "FernB", weight = 5, scale = { 0.8, 1.2 } },
		{ name = "FernC", weight = 3, scale = { 0.8, 1.2 } },
		{ name = "Undershrub", weight = 4, scale = { 0.7, 1.2 } },
		{ name = "UndershrubTall", weight = 2, scale = { 0.8, 1.2 } },
		{ name = "Grass", weight = 3, scale = { 0.8, 1.2 } },
		{ name = "Wildflowers", weight = 2, scale = { 0.8, 1.1 } },
		{ name = "Yarrow", weight = 1, scale = { 0.8, 1.1 } },
		{ name = "Clover", weight = 2, scale = { 0.8, 1.3 } },
	}),
	-- lawns, lots and clearings (terrain grass grows the blades): flowers, tall grass, weeds
	Grass = biome(22, {
		{ name = "GrassTall", weight = 6, scale = { 0.9, 1.4 } },
		{ name = "Wildflowers", weight = 4, scale = { 0.8, 1.2 } },
		{ name = "Yarrow", weight = 3, scale = { 0.8, 1.2 } },
		{ name = "Clover", weight = 2, scale = { 0.8, 1.2 } },
		{ name = "Undershrub", weight = 1, scale = { 0.7, 1.1 } },
		{ name = "FernB", weight = 1, scale = { 0.7, 1.0 } },
	}),
	LeafyGrass = biome(16, {
		{ name = "GrassTall", weight = 3, scale = { 0.8, 1.3 } },
		{ name = "FernA", weight = 2, scale = { 0.8, 1.2 } },
		{ name = "Wildflowers", weight = 2, scale = { 0.8, 1.2 } },
		{ name = "Undershrub", weight = 2, scale = { 0.7, 1.2 } },
	}),
} :: { [string]: Biome })

-- Roads grown over (docs/superpowers/specs/2026-12-04-overgrowth-design.md): the parts plants
-- grow on as well as terrain, how much of each district style's roads the grass has taken
-- (Util/RoadGrowth.cover lays it in patches, kerbs first), and what grows there. Styles not
-- listed keep their roads bare.
Foliage.ROAD_PARTS = table.freeze({ Road = true, ValleyRoad = true, DamRoad = true, Sidewalk = true })
-- Terrain paving (the plazas and lots between the towers) grows like a road: the same plants,
-- the same patches, as broken up as the district's roads.
Foliage.PAVED_TERRAIN =
	table.freeze({ Pavement = true, Asphalt = true, Concrete = true }) :: { [string]: boolean }
Foliage.ROAD_GROWTH = table.freeze({
	Forest = 0.85,
	Suburbs = 0.7,
	Reservoir = 0.6,
	RailYard = 0.55,
	Hospital = 0.5,
	Industrial = 0.45,
	Downtown = 0.45,
	Port = 0.4,
	Financial = 0.4,
	Contested = 0.3,
} :: { [string]: number })
Foliage.ROAD = biome(36, {
	{ name = "GrassTall", weight = 6, scale = { 1.0, 1.5 } },
	{ name = "Grass", weight = 5, scale = { 1.0, 1.4 } },
	{ name = "Tussock", weight = 3, scale = { 0.9, 1.3 }, kit = "Flora" },
	{ name = "Meadow", weight = 2, scale = { 0.8, 1.2 }, kit = "Flora" },
	{ name = "TussockDry", weight = 2, scale = { 0.9, 1.3 }, kit = "Flora" },
	{ name = "Wildflowers", weight = 2, scale = { 0.8, 1.2 } },
	{ name = "Foxtail", weight = 2, scale = { 0.8, 1.1 }, kit = "Flora" },
	{ name = "Dock", weight = 1, scale = { 0.8, 1.2 }, kit = "Flora" },
	{ name = "Nettle", weight = 1, scale = { 0.8, 1.2 }, kit = "Flora" },
	{ name = "Yarrow", weight = 1, scale = { 0.8, 1.2 } },
	{ name = "Undershrub", weight = 1, scale = { 0.7, 1.1 } },
	{ name = "BushLow", weight = 0.6, scale = { 0.7, 1.1 }, kit = "Flora" },
})

return table.freeze(Foliage)
