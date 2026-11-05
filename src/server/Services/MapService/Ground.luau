--!strict
-- Terrain for the greybox: a grass slab over the whole map (y -8..0), the
-- river channel and the sea, the raised reservoir behind the dam, hills on the
-- ridge with a sniping valley between two lines of them, and flooded pools in
-- downtown. Terrain is used only for ground, water and rock (brief §8).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local WorldLook = require(ReplicatedStorage.Shared.Config.WorldLook)

type Rect = Map.Rect

local TILE = 2048
-- Smooth terrain's collision surface sits ~2 studs above the top of a solid
-- fill, so the slab is filled 2 lower to put the walkable ground at y = 0.
local SURFACE_OFFSET = 2

local breathe = require(script.Parent.Breathe)

local Ground = {}

local terrain = Workspace.Terrain

local function fillRect(rect: Rect, y0: number, y1: number, material: Enum.Material)
	local size = Vector3.new(rect.x1 - rect.x0, y1 - y0, rect.z1 - rect.z0)
	local center = Vector3.new((rect.x0 + rect.x1) / 2, (y0 + y1) / 2, (rect.z0 + rect.z1) / 2)
	terrain:FillBlock(CFrame.new(center), size, material)
end

local function slab()
	local half = Map.HALF
	for x = -half, half - TILE, TILE do
		for z = -half, half - TILE, TILE do
			breathe()
			fillRect(
				{ x0 = x, z0 = z, x1 = x + TILE, z1 = z + TILE },
				-Map.GROUND_DEPTH - SURFACE_OFFSET,
				-SURFACE_OFFSET,
				Enum.Material.Grass
			)
		end
	end
end

-- Same depth as the slab, so the walkable surface doesn't move.
local function surface(rect: Rect, material: Enum.Material)
	local x = rect.x0
	while x < rect.x1 do
		local z = rect.z0
		while z < rect.z1 do
			breathe()
			fillRect({
				x0 = x,
				z0 = z,
				x1 = math.min(x + TILE, rect.x1),
				z1 = math.min(z + TILE, rect.z1),
			}, -Map.GROUND_DEPTH - SURFACE_OFFSET, -SURFACE_OFFSET, material)
			z += TILE
		end
		x += TILE
	end
end

-- City districts stand on paving, with overgrown lots left in it. Draws from its
-- own Random, so it never shifts the layout.
local function paving()
	local rng = Random.new(Map.SEED + 2)
	for _, district in Map.DISTRICTS do
		local material = WorldLook.PAVED[district.style]
		if material then
			local rect = district.rect
			surface(rect, material)
			local area = (rect.x1 - rect.x0) * (rect.z1 - rect.z0)
			local size = WorldLook.LOT_SIZE
			for _ = 1, math.floor(area / WorldLook.LOT_AREA) do
				local x = rng:NextNumber(rect.x0, rect.x1 - size.max)
				local z = rng:NextNumber(rect.z0, rect.z1 - size.max)
				surface({
					x0 = x,
					z0 = z,
					x1 = x + rng:NextNumber(size.min, size.max),
					z1 = z + rng:NextNumber(size.min, size.max),
				}, Enum.Material.Grass)
			end
		end
	end
end

-- Channel with a sand bed; water up to WATER_LEVEL.
local function waterBody(rect: Rect, depth: number)
	fillRect(rect, -depth - 6, -depth, Enum.Material.Sand)
	fillRect(rect, -depth, 0.5, Enum.Material.Air)
	fillRect(rect, -depth, Map.WATER_LEVEL, Enum.Material.Water)
end

-- Reservoir held back by the dam: earth berms around a basin filled to `level`.
local function reservoir()
	local r = Map.RESERVOIR
	local berm = 140
	fillRect({ x0 = r.x0 - berm, z0 = r.z0 - berm, x1 = r.x0, z1 = r.z1 }, 0, r.level + 6, Enum.Material.Rock)
	fillRect({ x0 = r.x1, z0 = r.z0 - berm, x1 = r.x1 + berm, z1 = r.z1 }, 0, r.level + 6, Enum.Material.Rock)
	fillRect(
		{ x0 = r.x0 - berm, z0 = r.z0 - berm, x1 = r.x1 + berm, z1 = r.z0 },
		0,
		r.level + 6,
		Enum.Material.Rock
	)
	fillRect(
		{ x0 = r.x0, z0 = r.z0, x1 = r.x1, z1 = r.z1 },
		-Map.RIVER_DEPTH - 6,
		-Map.RIVER_DEPTH,
		Enum.Material.Sand
	)
	fillRect({ x0 = r.x0, z0 = r.z0, x1 = r.x1, z1 = r.z1 }, -Map.RIVER_DEPTH, r.level, Enum.Material.Water)
end

-- Ridge: two lines of big hills with the sniping valley between them, plus
-- scattered smaller ones. Hills are spheres sunk deep so their slopes stay walkable.
local function ridgeHills(rng: Random): { Vector3 }
	local district = Map.district("Ridge")
	if district == nil then
		return {}
	end
	local rect = district.rect
	local valleyZ = -2600
	local tops = {}
	local function hill(x: number, z: number, height: number, radius: number)
		local center = Vector3.new(x, height - radius, z)
		breathe()
		terrain:FillBall(center, radius, Enum.Material.Grass)
		table.insert(tops, Vector3.new(x, height, z))
	end
	for x = rect.x0 + 500, rect.x1 - 500, 900 do
		hill(x + rng:NextNumber(-150, 150), valleyZ - rng:NextNumber(520, 700), rng:NextNumber(90, 150), 520)
		hill(x + rng:NextNumber(-150, 150), valleyZ + rng:NextNumber(520, 700), rng:NextNumber(70, 120), 480)
	end
	for _ = 1, 6 do
		local x = rng:NextNumber(rect.x0 + 300, rect.x1 - 300)
		local z = rng:NextNumber(rect.z0 + 300, valleyZ - 1300)
		hill(x, z, rng:NextNumber(40, 110), 420)
	end
	-- the radio tower hill
	local site = Map.SITES.RadioTower.position
	hill(site.X, site.Z, 150, 560)
	return tops
end

-- Shallow standing water in low downtown streets ("flooded").
local function floodPools(rng: Random)
	local district = Map.district("Downtown")
	if district == nil then
		return
	end
	local rect = district.rect
	for _ = 1, 14 do
		local x = rng:NextNumber(rect.x0 + 200, rect.x1 - 200)
		local z = rng:NextNumber(rect.z0 + 200, rect.z1 - 200)
		if not Map.isReserved(x, z, 40) then
			local w, d = rng:NextNumber(120, 280), rng:NextNumber(120, 280)
			local pool = { x0 = x - w / 2, z0 = z - d / 2, x1 = x + w / 2, z1 = z + d / 2 }
			fillRect(pool, -4, 0.5, Enum.Material.Air)
			fillRect(pool, -4, -0.6, Enum.Material.Water)
		end
	end
end

-- Builds all terrain. Returns hilltop points (for trees and lookouts).
function Ground.build(rng: Random): { Vector3 }
	terrain:Clear()
	slab()
	paving()
	for _, rect in Map.RIVER do
		waterBody(rect, Map.RIVER_DEPTH)
	end
	waterBody(Map.SEA, 40)
	reservoir()
	breathe()
	local tops = ridgeHills(rng)
	floodPools(rng)
	return tops
end

return Ground
