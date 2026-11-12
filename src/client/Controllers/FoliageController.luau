--!strict
-- Dense ground cover round the player (Config/Foliage). The world is cut into cells; every cell
-- within RADIUS of the camera is filled with plants chosen by a Random seeded from the cell, so
-- the same cell always grows the same plants, for every player. A ray down finds the ground at
-- each spot, and its terrain material picks the biome; anything that isn't terrain (a road, a
-- floor, a roof) stays bare. Cells that fall out of range give their plants back to a pool.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Foliage = require(ReplicatedStorage.Shared.Config.Foliage)

local FoliageController = { priority = 92 }

type Placed = { model: Model, name: string }

local kit: Instance? = nil
local folder: Folder
local pools: { [string]: { Model } } = {}
local cells: { [Vector2]: { Placed } } = {}
local rays = RaycastParams.new()
rays.FilterType = Enum.RaycastFilterType.Exclude
rays.IgnoreWater = false

local function take(name: string): Model?
	local pool = pools[name]
	if pool and #pool > 0 then
		return table.remove(pool)
	end
	local source = kit and kit:FindFirstChild(name)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	return source:Clone()
end

local function give(placed: Placed)
	placed.model.Parent = nil
	local pool = pools[placed.name]
	if pool == nil then
		pool = {}
		pools[placed.name] = pool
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

local function fill(key: Vector2)
	local placed: { Placed } = {}
	cells[key] = placed
	local size = Foliage.CELL
	local rng = Random.new((key.X * 73856093 + key.Y * 19349663 + Foliage.SEED) % 2147483647)
	-- the cell's material sets its biome; sample its centre first
	local x0, z0 = key.X * size, key.Y * size
	for _ = 1, Foliage.SAMPLES do
		local x, z = x0 + rng:NextNumber(0, size), z0 + rng:NextNumber(0, size)
		local hit = Workspace:Raycast(Vector3.new(x, 600, z), Vector3.new(0, -900, 0), rays)
		if hit and hit.Instance == Workspace.Terrain then
			local biome = Foliage.BIOMES[hit.Material.Name]
			if biome and #placed < biome.perCell then
				local entry = pick(rng, biome.plants)
				local model = take(entry.name)
				if model then
					local scale = rng:NextNumber(entry.scale[1], entry.scale[2])
					if math.abs(model:GetScale() - scale) > 0.01 then
						model:ScaleTo(scale)
					end
					local up = hit.Normal
					local frame = CFrame.lookAlong(
						hit.Position,
						Vector3.new(rng:NextNumber(-1, 1), 0, rng:NextNumber(-1, 1)).Unit,
						up
					)
					model:PivotTo(frame)
					model.Parent = folder
					table.insert(placed, { model = model, name = entry.name })
				end
			end
		else
			rng:NextNumber() -- keep the sequence the same whatever was hit
		end
	end
end

local function clear(key: Vector2)
	local placed = cells[key]
	if placed then
		for _, p in placed do
			give(p)
		end
		cells[key] = nil
	end
end

function FoliageController.start()
	local assets = ReplicatedStorage:WaitForChild("Assets", 30)
	kit = assets and assets:WaitForChild("Groundcover", 30)
	if kit == nil then
		return
	end
	folder = Instance.new("Folder")
	folder.Name = "Groundcover"
	folder.Parent = Workspace
	-- rays see the world, not the plants or the player
	rays.FilterDescendantsInstances = { folder }
	local radius = Foliage.RADIUS
	RunService.Heartbeat:Connect(function()
		local camera = Workspace.CurrentCamera
		if camera == nil then
			return
		end
		local at = camera.CFrame.Position
		local cx, cz = math.floor(at.X / Foliage.CELL), math.floor(at.Z / Foliage.CELL)
		-- drop cells out of range
		for key in cells do
			if math.abs(key.X - cx) > radius + 1 or math.abs(key.Y - cz) > radius + 1 then
				clear(key)
			end
		end
		-- fill the nearest empty cells first, a few a frame
		local budget = Foliage.BUDGET_PER_FRAME
		for ring = 0, radius do
			for dx = -ring, ring do
				for dz = -ring, ring do
					if math.max(math.abs(dx), math.abs(dz)) == ring then
						local key = Vector2.new(cx + dx, cz + dz)
						if cells[key] == nil then
							fill(key)
							budget -= 1
							if budget <= 0 then
								return
							end
						end
					end
				end
			end
		end
	end)
end

return FoliageController
