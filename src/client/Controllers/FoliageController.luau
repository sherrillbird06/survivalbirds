--!strict
-- Dense ground cover round the player (Config/Foliage). The world is cut into cells; every cell
-- within RADIUS of the camera is filled with plants chosen by a Random seeded from the cell, so
-- the same cell always grows the same plants, for every player. A ray down finds the ground at
-- each spot, and its terrain material picks the biome. Roads and sidewalks (Foliage.ROAD_PARTS)
-- grow the road biome where their district's roads are grown over (Util/RoadGrowth), counted
-- apart from the terrain's plants; anything else (a floor, a roof) stays bare. Cells that fall
-- out of range give their plants back to a pool.
-- Cells are keyed by a number made from their coordinates: a Vector2 key is a new object every
-- frame, so a table never finds it again and the same cells were refilled endlessly.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Foliage = require(ReplicatedStorage.Shared.Config.Foliage)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local RoadGrowth = require(ReplicatedStorage.Shared.Util.RoadGrowth)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)

local FoliageController = { priority = 92 }

type Placed = { model: Model, key: string }
type Cell = { x: number, z: number, placed: { Placed } }

local kits: { [string]: Instance } = {}
local folder: Folder
local pools: { [string]: { Model } } = {}
local cells: { [number]: Cell } = {}
local rays = RaycastParams.new()
rays.FilterType = Enum.RaycastFilterType.Exclude
rays.IgnoreWater = false

local function take(key: string, kitName: string, name: string): Model?
	local pool = pools[key]
	if pool and #pool > 0 then
		return table.remove(pool)
	end
	local kit = kits[kitName]
	local source = kit and kit:FindFirstChild(name)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	return source:Clone()
end

local function give(placed: Placed)
	placed.model.Parent = nil
	local pool = pools[placed.key]
	if pool == nil then
		pool = {}
		pools[placed.key] = pool
	end
	table.insert(pool, placed.model)
end

local function pick(rng: Random, plants: { Foliage.Entry }): Foliage.Entry
	local total = 0
	for _, entry in plants do
		total += entry.weight
	end
	local roll = rng:NextNumber() * total
	for _, entry in plants do
		roll -= entry.weight
		if roll <= 0 then
			return entry
		end
	end
	return plants[#plants]
end

local function cellKey(x: number, z: number): number
	return (x + 32768) * 65536 + (z + 32768)
end

-- Stands one plant from `biome` at the hit, scaled and turned by the cell's Random.
local function grow(rng: Random, biome: Foliage.Biome, hit: RaycastResult, placed: { Placed })
	local entry = pick(rng, biome.plants)
	local kitName = entry.kit or "Groundcover"
	local key = kitName .. "/" .. entry.name
	local model = take(key, kitName, entry.name)
	if model then
		local scale = rng:NextNumber(entry.scale[1], entry.scale[2])
		if math.abs(model:GetScale() - scale) > 0.01 then
			model:ScaleTo(scale)
		end
		local frame = CFrame.lookAlong(
			hit.Position,
			Vector3.new(rng:NextNumber(-1, 1), 0, rng:NextNumber(-1, 1)).Unit,
			hit.Normal
		)
		model:PivotTo(frame)
		model.Parent = folder
		table.insert(placed, { model = model, key = key })
	end
end

local function fill(cx: number, cz: number)
	local placed: { Placed } = {}
	cells[cellKey(cx, cz)] = { x = cx, z = cz, placed = placed }
	local size = Foliage.CELL
	local rng = Random.new((cx * 73856093 + cz * 19349663 + Foliage.SEED) % 2147483647)
	local x0, z0 = cx * size, cz * size
	local onTerrain, onRoad = 0, 0
	for _ = 1, Foliage.SAMPLES do
		local x, z = x0 + rng:NextNumber(0, size), z0 + rng:NextNumber(0, size)
		local hit = Workspace:Raycast(Vector3.new(x, 600, z), Vector3.new(0, -900, 0), rays)
		local part = hit and hit.Instance
		local paved = hit and part == Workspace.Terrain and Foliage.PAVED_TERRAIN[hit.Material.Name]
		if hit and part == Workspace.Terrain and not paved then
			local biome = Foliage.BIOMES[hit.Material.Name]
			if biome and onTerrain < biome.perCell then
				onTerrain += 1
				grow(rng, biome, hit, placed)
			end
		elseif hit and part and (paved or part:IsA("BasePart") and Foliage.ROAD_PARTS[part.Name]) then
			local district = Map.districtAt(hit.Position.X, hit.Position.Z)
			-- grown over by the district, and more where its road has failed
			local growth = if district
				then RoadGrowth.at(
					Foliage.ROAD_GROWTH[district.style] or 0,
					hit.Position.X,
					hit.Position.Z,
					Roads.AGE[district.style] or 0.6
				)
				else 0
			-- a plaza has no kerbs: grow it as a road half way out
			local edge = if paved
				then 0.5
				else RoadGrowth.edge((part :: BasePart).CFrame, (part :: BasePart).Size, hit.Position)
			if
				rng:NextNumber() < RoadGrowth.cover(growth, hit.Position.X, hit.Position.Z, edge)
				and onRoad < Foliage.ROAD.perCell
			then
				onRoad += 1
				grow(rng, Foliage.ROAD, hit, placed)
			end
		else
			rng:NextNumber() -- keep the sequence the same whatever was hit
		end
	end
end

local function clear(key: number)
	local cell = cells[key]
	if cell then
		for _, p in cell.placed do
			give(p)
		end
		cells[key] = nil
	end
end

function FoliageController.start()
	local assets = ReplicatedStorage:WaitForChild("Assets", 30)
	local groundcover = assets and assets:WaitForChild("Groundcover", 30)
	if assets == nil or groundcover == nil then
		return
	end
	kits.Groundcover = groundcover
	local flora = assets:FindFirstChild("Flora")
	if flora then
		kits.Flora = flora
	end
	folder = Instance.new("Folder")
	folder.Name = "Groundcover"
	folder.Parent = Workspace
	-- rays see the world, not the plants or the player
	rays.FilterDescendantsInstances = { folder }
	local radius = Foliage.RADIUS
	local function profiledFoliage()
		local camera = Workspace.CurrentCamera
		if camera == nil then
			return
		end
		local at = camera.CFrame.Position
		local cx, cz = math.floor(at.X / Foliage.CELL), math.floor(at.Z / Foliage.CELL)
		-- drop cells out of range
		for key, cell in cells do
			if math.abs(cell.x - cx) > radius + 1 or math.abs(cell.z - cz) > radius + 1 then
				clear(key)
			end
		end
		-- fill the nearest empty cells first, a few a frame
		local budget = Foliage.BUDGET_PER_FRAME
		for ring = 0, radius do
			for dx = -ring, ring do
				for dz = -ring, ring do
					if math.max(math.abs(dx), math.abs(dz)) == ring then
						if cells[cellKey(cx + dx, cz + dz)] == nil then
							fill(cx + dx, cz + dz)
							budget -= 1
							if budget <= 0 then
								return
							end
						end
					end
				end
			end
		end
	end
	RunService.Heartbeat:Connect(function()
		debug.profilebegin("AG_Foliage")
		profiledFoliage()
		debug.profileend()
	end)
end

return FoliageController
