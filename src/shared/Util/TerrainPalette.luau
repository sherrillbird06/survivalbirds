--!strict
-- Turns Config/TerrainPalette into numbered terrain slots and sets them, so any place can load the
-- same ground. `plan` is pure; `apply` and `applyWater` touch the engine.
-- The place needs Expanded Terrain switched on by hand (Workspace, Studio only) and the variants made
-- first (the zone kit's scripts/studio/setup_zone_kit.luau, which comes with its branch).

local Palette = require(script.Parent.Parent.Config.TerrainPalette)

export type Slot = {
	slot: number,
	name: string,
	wet: boolean,
	base: Enum.Material,
	variant: string,
	tint: Color3,
}

local TerrainPalette = {}

function TerrainPalette.variant(name: string, wet: boolean?): string
	return `AG_Ground_{name}{if wet then "_Wet" else ""}`
end

-- The image a variant takes its map from: the export's file name without ".png".
function TerrainPalette.mapName(name: string, map: "Color" | "Normal" | "Roughness", wet: boolean?): string
	return `Ground_{name}{if wet then "_Wet" else ""}_{map}`
end

-- Dry slots first, then the wet twins in the same order: a twin is always its dry slot + #grounds.
function TerrainPalette.plan(grounds: { Palette.Ground }?): { Slot }
	local list = grounds or Palette.GROUNDS
	local count = #list
	assert(
		Palette.FIRST_SLOT + count * 2 - 1 <= Palette.LAST_SLOT,
		"the palette has more materials than slots"
	)
	local slots: { Slot } = table.create(count * 2)
	for twin = 0, 1 do
		local wet = twin == 1
		for i, ground in list do
			local tint = ground.tint
			if wet and ground.base == Enum.Material.Grass then
				local keep = Palette.WET_BLADES
				tint = Color3.new(tint.R * keep, tint.G * keep, tint.B * keep)
			end
			slots[twin * count + i] = {
				slot = Palette.FIRST_SLOT + twin * count + i - 1,
				name = ground.name,
				wet = wet,
				base = ground.base,
				variant = TerrainPalette.variant(ground.name, wet),
				tint = tint,
			}
		end
	end
	return slots
end

local slots: { [string]: number } = {}
for _, entry in TerrainPalette.plan() do
	slots[entry.variant] = entry.slot
end
-- The slot number to paint with (Terrain:WriteVoxelChannels, SolidMaterialIndex).
function TerrainPalette.slotOf(name: string, wet: boolean?): number
	return slots[TerrainPalette.variant(name, wet)] or error(`no ground called {name}`, 2)
end

-- Sets every slot whose variant is in `library` (MaterialService) on the right base material. A slot
-- without its variant would paint the ground purple, so it is left alone.
-- -> the variants that are missing or on the wrong base
function TerrainPalette.apply(terrain: Terrain, library: Instance): { string }
	local missing: { string } = {}
	for _, entry in TerrainPalette.plan() do
		local variant = library:FindFirstChild(entry.variant)
		if variant and variant:IsA("MaterialVariant") and variant.BaseMaterial == entry.base then
			terrain:SetMaterialSlot(entry.slot, entry.base, entry.variant, entry.tint)
		else
			table.insert(missing, entry.variant)
		end
	end
	return missing
end

-- The one water setting for the world. It changes every river and pool in the place, so it is a call
-- of its own.
function TerrainPalette.applyWater(terrain: Terrain)
	local water = Palette.WATER
	terrain.WaterTransparency = water.transparency
	terrain.WaterReflectance = water.reflectance
	terrain.WaterWaveSize = water.waveSize
	terrain.WaterWaveSpeed = water.waveSpeed
	terrain.WaterColor = water.color
end

return TerrainPalette
