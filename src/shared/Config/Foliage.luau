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

export type Entry = { name: string, weight: number, scale: { number } }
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

return table.freeze(Foliage)
