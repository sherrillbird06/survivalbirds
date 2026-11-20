--!strict
-- Builds the forest (Config/Wild): takes the stamped trees and cabins out of the district,
-- turns the ground to forest floor, sets the locations down on levelled ground, then composes
-- the woods around them. Does nothing in a place built without Assets.Wild.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Wild = require(ReplicatedStorage.Shared.Config.Wild)
local Layout = require(ReplicatedStorage.Shared.Config.WildLayout)
local Kit = require(script.Parent.Kit)
local Regions = require(script.Parent.Regions)
local breathe = require(script.Parent.Breathe)
local TownSection = require(script.Parent.TownSection)

-- How far (x, z) is inside a ride (Wild.RIDES): > 0 inside, by how much.
local function inRide(x: number, z: number): boolean
	local p = Vector2.new(x, z)
	for _, ride in Wild.RIDES do
		local ab = ride.b - ride.a
		local t = math.clamp((p - ride.a):Dot(ab) / ab:Dot(ab), 0, 1)
		if (p - (ride.a + ab * t)).Magnitude < ride.half then
			return true
		end
	end
	return false
end

type Rect = { x0: number, z0: number, x1: number, z1: number }
type Taken = { x: number, z: number, half: Vector2 }
type Spot = { x: number, z: number, gap: number }

local VOXEL = 4
local HASH = 40 -- wider than any two gaps need
local SEARCH_RINGS = 10
local SEARCH_STEP = 40

local WildSection = {}

-- The stamped trees and plants, kept when the imported kit is older than Config/Wild and is
-- missing the trees meant to replace them, so the Ridge is never left bare.
local OLD_GROWTH = {
	Trunk = true,
	TreePine = true,
	TreeBroad = true,
	TreeSlim = true,
	TreeDead = true,
	Bush = true,
	Fern = true,
}

local function missingTrees(source: Instance): boolean
	for _, entry in Wild.SCATTER do
		if entry.trunk and source:FindFirstChild(entry.model) == nil then
			return true
		end
	end
	return false
end

local function clear(district: Instance, keepTrees: boolean)
	for _, child in district:GetChildren() do
		breathe()
		if Wild.DROP[child.Name] and not (keepTrees and OLD_GROWTH[child.Name]) then
			child:Destroy()
		end
	end
end

local function forestFloor(rect: Rect)
	local step = 512
	for x = rect.x0, rect.x1 - 1, step do
		for z = rect.z0, rect.z1 - 1, step do
			local low = Vector3.new(x, -60, z)
			local high = Vector3.new(x + step, 400, z + step)
			local region = Region3.new(low, high):ExpandToGrid(VOXEL)
			for _, from in { Enum.Material.Grass, Enum.Material.LeafyGrass } do
				Workspace.Terrain:ReplaceMaterial(region, VOXEL, from, Enum.Material.Mud)
				task.wait()
			end
		end
	end
end

-- Low swells so nothing's a flat plane, with bedrock breaking through here and there. Clear of
-- the road. Balls sunk deep, so all that shows is the top of one.

-- Grass comes back where light reaches: clearings (low-frequency noise), the valley floor and
-- its shoulders. Terrain grass is the engine's own, so these patches grow real swaying blades.
local function clearings(rect: Rect)
	local cell = Wild.GRASS_CELL
	for x = rect.x0, rect.x1 - cell, cell do
		breathe()
		for z = rect.z0, rect.z1 - cell, cell do
			local cx, cz = x + cell / 2, z + cell / 2
			local n = math.noise(cx / 260, cz / 260, 7.3) + 0.35 * math.noise(cx / 70, cz / 70, 2.1)
			local valley = math.abs(cz - Wild.VALLEY_Z) < Wild.VALLEY_HALF
			if n > Wild.GRASS_THRESHOLD or (valley and n > Wild.GRASS_THRESHOLD - 0.4) then
				local region = Region3.new(Vector3.new(x, -30, z), Vector3.new(x + cell, 220, z + cell))
					:ExpandToGrid(VOXEL)
				Workspace.Terrain:ReplaceMaterial(region, VOXEL, Enum.Material.Mud, Enum.Material.Grass)
			end
		end
	end
end

local function relief(rect: Rect, rng: Random)
	local function spot(): (number, number)
		return rng:NextNumber(rect.x0, rect.x1), rng:NextNumber(rect.z0, rect.z1)
	end
	for _ = 1, Wild.HUMMOCKS do
		breathe()
		local x, z = spot()
		local radius = rng:NextNumber(Wild.HUMMOCK_RADIUS[1], Wild.HUMMOCK_RADIUS[2])
		if
			math.abs(z - Wild.VALLEY_Z) > Wild.ROAD_HALF + radius
			and not Map.isReserved(x, z, radius)
			and not Map.isWater(x, z, radius + 12)
		then
			local rise = rng:NextNumber(Wild.HUMMOCK_RISE[1], Wild.HUMMOCK_RISE[2])
			local ground = Regions.groundY(x, z)
			local sunk = radius * 2.4
			Workspace.Terrain:FillBall(Vector3.new(x, ground + rise - sunk, z), sunk, Enum.Material.Mud)
		end
	end
	for _ = 1, Wild.OUTCROPS do
		breathe()
		local x, z = spot()
		local radius = rng:NextNumber(Wild.OUTCROP_RADIUS[1], Wild.OUTCROP_RADIUS[2])
		if
			math.abs(z - Wild.VALLEY_Z) > Wild.ROAD_HALF + radius * 2
			and not Map.isReserved(x, z, radius * 2)
			and not Map.isWater(x, z, radius + 12)
		then
			local ground = Regions.groundY(x, z)
			for _ = 1, 4 do
				local at = Vector3.new(
					x + rng:NextNumber(-1, 1) * radius,
					ground - radius * rng:NextNumber(0.3, 0.72),
					z + rng:NextNumber(-1, 1) * radius
				)
				Workspace.Terrain:FillBall(at, radius * rng:NextNumber(0.6, 1), Enum.Material.Rock)
			end
		end
	end
end

-- Whole voxels only: a part-filled voxel keeps its ground and pokes up through whatever is
-- built on it. Returns the height of the surface that leaves: smooth terrain settles half a
-- voxel above its last full voxel, and only after a frame, so it can't be measured here.
local function level(center: Vector3, half: Vector2): number
	local top = math.round(Regions.groundY(center.X, center.Z) / VOXEL) * VOXEL
	local x0 = math.floor((center.X - half.X) / VOXEL) * VOXEL
	local x1 = math.ceil((center.X + half.X) / VOXEL) * VOXEL
	local z0 = math.floor((center.Z - half.Y) / VOXEL) * VOXEL
	local z1 = math.ceil((center.Z + half.Y) / VOXEL) * VOXEL
	local ground = Region3.new(Vector3.new(x0, top - 2 * VOXEL, z0), Vector3.new(x1, top, z1))
	local air = Region3.new(Vector3.new(x0, top, z0), Vector3.new(x1, top + 12 * VOXEL, z1))
	Workspace.Terrain:FillRegion(ground, VOXEL, Enum.Material.Mud)
	Workspace.Terrain:FillRegion(air, VOXEL, Enum.Material.Air)
	return top + VOXEL / 2
end

local function isClear(taken: { Taken }, x: number, z: number, half: Vector2, margin: number): boolean
	for _, other in taken do
		if
			math.abs(x - other.x) < half.X + other.half.X + margin
			and math.abs(z - other.z) < half.Y + other.half.Y + margin
		then
			return false
		end
	end
	return true
end

local function flatEnough(x: number, z: number, half: Vector2): boolean
	local lowest, highest = math.huge, -math.huge
	for _, fx in { -1, 0, 1 } do
		for _, fz in { -1, 0, 1 } do
			local y = Regions.groundY(x + fx * half.X, z + fz * half.Y)
			lowest = math.min(lowest, y)
			highest = math.max(highest, y)
		end
	end
	return highest - lowest <= Wild.MAX_LOCATION_SLOPE and highest <= Wild.MAX_LOCATION_HEIGHT
end

local function usable(rect: Rect, taken: { Taken }, x: number, z: number, half: Vector2): boolean
	local radius = math.max(half.X, half.Y)
	return x - half.X > rect.x0
		and x + half.X < rect.x1
		and z - half.Y > rect.z0
		and z + half.Y < rect.z1
		and not Map.isWater(x, z, radius + 10)
		and not Map.isReserved(x, z, radius)
		and isClear(taken, x, z, half, 10)
		and flatEnough(x, z, half)
end

-- The nearest level ground to `near`, or nil. A shoulder site only slides along the road.
local function findGround(
	rect: Rect,
	taken: { Taken },
	near: Vector3,
	half: Vector2,
	shoulder: boolean?
): Vector3?
	if usable(rect, taken, near.X, near.Z, half) then
		return near
	end
	for ring = 1, SEARCH_RINGS do
		local reach = ring * SEARCH_STEP
		for slice = 0, 7 do
			local angle = slice / 8 * math.pi * 2
			local x = near.X + math.cos(angle) * reach
			local z = if shoulder then near.Z else near.Z + math.sin(angle) * reach
			breathe()
			if usable(rect, taken, x, z, half) then
				return Vector3.new(x, 0, z)
			end
		end
	end
	return nil
end

-- Stained timber walls: the painted clapboard comes off (it read as procedural paint) and the
-- sheathing behind takes the engine's own wood planks, each cabin a different stain. No brick on
-- houses. The flat plant cards come off too.
local STAINS = {
	Color3.fromRGB(104, 84, 64),
	Color3.fromRGB(88, 74, 60),
	Color3.fromRGB(118, 98, 76),
	Color3.fromRGB(80, 72, 64),
}
local wallIndex = 0
local function dressWalls(model: Instance)
	wallIndex += 1
	local stain = STAINS[(wallIndex - 1) % #STAINS + 1]
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			if part.Name == "Siding" or Wild.STRIP[part.Name] then
				part:Destroy()
			elseif part.Name == "Sheath" then
				local look = part:FindFirstChildOfClass("SurfaceAppearance")
				if look then
					look:Destroy()
				end
				part.Material = Enum.Material.WoodPlanks
				part.Color = stain
			end
		end
	end
end

local function placeLocation(parent: Instance, source: Instance, name: string, center: Vector3, yaw: number)
	local model = source:FindFirstChild(name)
	if model == nil or not model:IsA("Model") then
		return
	end
	local y = level(center, Wild.FOOTPRINT[name])
	local frame = CFrame.new(center.X, y, center.Z) * CFrame.Angles(0, math.rad(yaw), 0)
	if name == "House" and TownSection.ready() then
		-- a lodge or a farmhouse from the house kit, kept, damaged or a ruin
		local local_ = Random.new(math.floor(center.X * 7 + center.Z * 3))
		local kinds = { "TownLodge", "TownLodgeDamaged", "TownLodgeRuin", "TownFarm", "TownFarmDamaged" }
		TownSection.house(parent, kinds[local_:NextInteger(1, #kinds)], frame, local_)
		return
	end
	local placed = model:Clone()
	placed:PivotTo(frame)
	dressWalls(placed)
	for _, entry in Layout.COLLIDERS do
		if entry.asset == name then
			local part = Instance.new("Part")
			part.Name = "Collider"
			part.Anchored = true
			part.Transparency = 1
			part.CastShadow = false
			part.CanTouch = false
			part.Size = entry.size
			part.CFrame = frame * CFrame.new(entry.position)
			part.Parent = placed
		end
	end
	for _, entry in Layout.PANES do
		if entry.asset == name then
			Kit.pane(placed, entry.size, frame * CFrame.new(entry.position))
		end
	end
	for _, entry in Layout.LOOT do
		if entry.asset == name then
			local at = frame * CFrame.new(entry.position)
			Kit.crate(placed, at.Position.X, at.Position.Z, entry.yaw + math.rad(yaw), at.Position.Y)
		end
	end
	placed.Parent = parent
end

-- The frame house as a suburb house (City.luau): its walls painted, and either the full
-- colliders and breakable windows so you can walk in, or (most of them, to keep the part count
-- where the greybox houses had it) one solid body with the porch, steps and chimney outside it.
-- No loot crates either way: the suburbs' loot stays where it was.
local HOUSE_BODY = { half = Vector3.new(17.2, 0, 12.2), size = Vector3.new(34, 21.6, 24), y = 12.4 }

function WildSection.canHouse(): boolean
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local source = assets and assets:FindFirstChild("Wild")
	return Wild.ENABLED and source ~= nil and source:FindFirstChild("House") ~= nil
end

function WildSection.house(parent: Instance, frame: CFrame, enterable: boolean)
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local source = assets and assets:FindFirstChild("Wild")
	local model = source and source:FindFirstChild("House")
	if model == nil or not model:IsA("Model") then
		return
	end
	local placed = model:Clone()
	placed:PivotTo(frame)
	dressWalls(placed)
	local function collider(size: Vector3, at: CFrame)
		local part = Instance.new("Part")
		part.Name = "Collider"
		part.Anchored = true
		part.Transparency = 1
		part.CastShadow = false
		part.CanTouch = false
		part.Size = size
		part.CFrame = at
		part.Parent = placed
	end
	if enterable then
		for _, entry in Layout.COLLIDERS do
			if entry.asset == "House" then
				collider(entry.size, frame * CFrame.new(entry.position))
			end
		end
		for _, entry in Layout.PANES do
			if entry.asset == "House" then
				Kit.pane(placed, entry.size, frame * CFrame.new(entry.position))
			end
		end
	else
		collider(HOUSE_BODY.size, frame * CFrame.new(0, HOUSE_BODY.y, 0))
		for _, entry in Layout.COLLIDERS do
			local p = entry.position
			local outside = math.abs(p.X) > HOUSE_BODY.half.X or math.abs(p.Z) > HOUSE_BODY.half.Z
			if entry.asset == "House" and outside then
				collider(entry.size, frame * CFrame.new(p))
			end
		end
	end
	placed.Parent = parent
end

local function placeLocations(parent: Instance, source: Instance, rect: Rect, rng: Random): { Taken }
	local taken: { Taken } = {}
	local function put(name: string, near: Vector3, yaw: number, shoulder: boolean?)
		local half = Wild.FOOTPRINT[name]
		local center = findGround(rect, taken, near, half, shoulder)
		if center then
			table.insert(taken, { x = center.X, z = center.Z, half = half })
			placeLocation(parent, source, name, center, yaw)
		end
		breathe()
	end
	for _, place in Wild.PLACES do
		put(place.model, place.near, place.yaw, place.shoulder)
	end
	for name, count in Wild.ROLLED do
		for _ = 1, count do
			local near = Vector3.new(rng:NextNumber(rect.x0, rect.x1), 0, rng:NextNumber(rect.z0, rect.z1))
			put(name, near, rng:NextInteger(0, 3) * 90 + rng:NextNumber(-8, 8))
		end
	end
	return taken
end

local function trunkCollider(parent: Instance, x: number, y: number, z: number, width: number)
	local part = Instance.new("Part")
	part.Name = "TrunkCollider"
	part.Shape = Enum.PartType.Cylinder
	part.Anchored = true
	part.Transparency = 1
	part.CastShadow = false
	part.CanTouch = false
	part.Size = Vector3.new(30, width, width)
	part.CFrame = CFrame.new(x, y + 15, z) * CFrame.Angles(0, 0, math.rad(90))
	part.Parent = parent
end

local function scatter(parent: Instance, source: Instance, rect: Rect, taken: { Taken }, rng: Random)
	local cells: { [number]: { Spot } } = {}
	local function cellKey(cx: number, cz: number): number
		return cx * 100003 + cz
	end
	local function roomFor(x: number, z: number, gap: number): boolean
		local cx, cz = math.floor(x / HASH), math.floor(z / HASH)
		for ox = -1, 1 do
			for oz = -1, 1 do
				local cell = cells[cellKey(cx + ox, cz + oz)]
				if cell then
					for _, other in cell do
						local need = (gap + other.gap) * 0.5
						local dx, dz = x - other.x, z - other.z
						if dx * dx + dz * dz < need * need then
							return false
						end
					end
				end
			end
		end
		return true
	end
	local function claim(x: number, z: number, gap: number)
		local key = cellKey(math.floor(x / HASH), math.floor(z / HASH))
		local cell = cells[key]
		if cell == nil then
			cell = {}
			cells[key] = cell
		end
		table.insert(cell :: { Spot }, { x = x, z = z, gap = gap })
	end

	local groves = {}
	for _ = 1, Wild.GROVES do
		table.insert(groves, {
			x = rng:NextNumber(rect.x0, rect.x1),
			z = rng:NextNumber(rect.z0, rect.z1),
			radius = rng:NextNumber(Wild.GROVE_RADIUS[1], Wild.GROVE_RADIUS[2]),
		})
	end
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local flora = assets and assets:FindFirstChild("Flora")
	for _, entry in Wild.SCATTER do
		local from = if entry.kit == "Flora" then flora else source
		local model = from and from:FindFirstChild(entry.model)
		if model and model:IsA("Model") then
			local folder = Instance.new("Folder")
			folder.Name = entry.model
			folder.Parent = parent
			local placed = 0
			for _ = 1, entry.count * 3 do
				if placed >= entry.count then
					break
				end
				breathe()
				local x, z
				if entry.grove and rng:NextNumber() < 0.85 then
					local grove = groves[rng:NextInteger(1, #groves)]
					local angle = rng:NextNumber(0, math.pi * 2)
					local reach = math.sqrt(rng:NextNumber()) * grove.radius
					x, z = grove.x + math.cos(angle) * reach, grove.z + math.sin(angle) * reach
				else
					x, z = rng:NextNumber(rect.x0, rect.x1), rng:NextNumber(rect.z0, rect.z1)
				end
				local valley = math.abs(z - Wild.VALLEY_Z)
				local thinned = entry.trunk ~= nil
					and (valley < Wild.VALLEY_HALF and rng:NextNumber() > Wild.VALLEY_TREES or inRide(x, z))
				local half = Vector2.new(entry.gap / 2, entry.gap / 2)
				if
					x > rect.x0
					and x < rect.x1
					and z > rect.z0
					and z < rect.z1
					and valley > Wild.ROAD_HALF
					and not thinned
					and isClear(taken, x, z, half, if entry.trunk then 6 else 0)
					and not Map.isWater(x, z, entry.gap + 6)
					and not Map.isReserved(x, z, entry.gap)
					and roomFor(x, z, entry.gap)
				then
					claim(x, z, entry.gap)
					local y = Regions.groundY(x, z)
					local copy = model:Clone()
					local scale = rng:NextNumber(entry.scale[1], entry.scale[2])
					copy:ScaleTo(scale)
					copy:PivotTo(
						CFrame.new(x, y - 0.25, z) * CFrame.Angles(0, rng:NextNumber(0, math.pi * 2), 0)
					)
					copy.Parent = folder
					if entry.trunk then
						trunkCollider(folder, x, y, z, entry.trunk * scale)
					end
					placed += 1
				end
			end
		end
	end
end

function WildSection.build(map: Instance)
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local source = assets and assets:FindFirstChild("Wild")
	local district = Map.district(Wild.DISTRICT)
	local folder = map:FindFirstChild(Wild.DISTRICT)
	if not Wild.ENABLED or source == nil or district == nil or folder == nil then
		return
	end
	local rect: Rect = district.rect
	local rng = Random.new(Wild.SEED)
	local keepTrees = missingTrees(source)
	if keepTrees then
		warn(
			"[WildSection] Assets.Wild is missing the new trees; keeping the old forest. Import Wild_Kit.fbx."
		)
	end
	clear(folder, keepTrees)
	forestFloor(rect)
	clearings(rect)
	relief(rect, rng)
	local section = Instance.new("Folder")
	section.Name = "WildSection"
	section.Parent = map
	local taken = placeLocations(section, source, rect, rng)
	scatter(section, source, rect, taken, rng)
end

return WildSection
