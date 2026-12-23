--!strict
-- The ground every zone is painted with: twelve materials, each with a wet twin. Expanded Terrain
-- gives a place 62 slots; the engine's own fill 2-22, so the palette starts at 23 and its wet half
-- follows. Util/TerrainPalette turns this into slots and sets them.
-- Maps: assets/export/Zone_Kit/ground, sculpted by assets/blender/scripts/build_grounds.py; each twin
-- has its own set. The variants a place needs are made by scripts/studio/setup_zone_kit.luau.

local M = Enum.Material

export type Ground = {
	name: string,
	base: Enum.Material,
	tint: Color3,
	regular: boolean?, -- laid in a grid (slabs): keeps its tiles square instead of breaking them up
}

local WHITE = Color3.new(1, 1, 1) -- the map carries the colour

local TerrainPalette = {}

TerrainPalette.FIRST_SLOT = 23
TerrainPalette.LAST_SLOT = 63 -- the engine's limit
TerrainPalette.ZONE_EXTRAS = 3 -- materials one zone may add after the palette
TerrainPalette.STUDS_PER_TILE = 16

-- No ground is based on Grass, the one material the engine grows its own blades on (owner, 2026-12-22:
-- off, the plant kit covers the ground instead). LeafyGrass keeps the meadows' footsteps. The meadow maps
-- are pale and the tint is what makes them olive or straw: ground_lib.py's TINT takes the same two tints
-- (and WET_MEADOW) back out of the maps, so change both together.
TerrainPalette.GROUNDS = table.freeze({
	{ name = "RuderalMeadow", base = M.LeafyGrass, tint = Color3.fromRGB(146, 140, 104) },
	{ name = "DryMeadow", base = M.LeafyGrass, tint = Color3.fromRGB(190, 172, 134) },
	{ name = "Trampled", base = M.Ground, tint = WHITE },
	{ name = "WetMud", base = M.Mud, tint = WHITE },
	{ name = "SiltBank", base = M.Mud, tint = WHITE },
	{ name = "Ballast", base = M.Slate, tint = WHITE },
	{ name = "Cinder", base = M.Basalt, tint = WHITE },
	{ name = "CrushedBrick", base = M.Ground, tint = WHITE },
	{ name = "ForestLitter", base = M.Ground, tint = WHITE },
	{ name = "DirtySand", base = M.Sand, tint = WHITE },
	{ name = "OldAsphalt", base = M.Asphalt, tint = WHITE },
	{ name = "ConcreteSlab", base = M.Concrete, tint = WHITE, regular = true },
} :: { Ground })

-- The wet maps are already dark, except the meadows': their tint keeps this much of each channel of the
-- dry one, and their maps are baked for it.
TerrainPalette.WET_MEADOW = 0.78

-- One murky, still water for the whole world.
TerrainPalette.WATER = table.freeze({
	transparency = 0.18,
	reflectance = 0.35,
	waveSize = 0.03,
	waveSpeed = 4,
	color = Color3.fromRGB(58, 62, 48),
})

return table.freeze(TerrainPalette)
