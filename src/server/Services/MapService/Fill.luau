--!strict
-- World fill (Config/Fill): spreads the street kit (ReplicatedStorage.Assets.StreetKit) over
-- the districts the city doesn't dress. Wired pole lines down the roads, abandoned cars and
-- jams, checkpoints at district borders, survivor camps, dumped furniture, fence runs, trees
-- along the verges and in the lots, and grass planted round all of it the way the benchmark
-- street does. Everything stands on what a ray
-- finds (terrain, road or sidewalk) and keeps clear of buildings, water and the game's sites.
-- Runs last in the build, from its own Random. Does nothing without Assets.StreetKit.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Benchmark = require(ReplicatedStorage.Shared.Config.Benchmark)
local FillConfig = require(ReplicatedStorage.Shared.Config.Fill)
local GlassConfig = require(ReplicatedStorage.Shared.Config.Glass)
local Layout = require(ReplicatedStorage.Shared.Config.StreetKitLayout)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local RoadGrowth = require(ReplicatedStorage.Shared.Util.RoadGrowth)
local Wild = require(ReplicatedStorage.Shared.Config.Wild)
local breathe = require(script.Parent.Breathe)

type Rect = Map.Rect
type Road =
	{ part: BasePart, centre: Vector3, along: Vector3, across: Vector3, length: number, width: number }

local Fill = {}

local GROUND: { [string]: boolean } =
	{ Road = true, ValleyRoad = true, DamRoad = true, Sidewalk = true, Bridge = true, Platform = true }
local ROAD: { [string]: boolean } = { Road = true, ValleyRoad = true, DamRoad = true }
local TAU = 2 * math.pi

local rng = Random.new(Map.SEED + FillConfig.SEED_OFFSET)
local kit: Instance
local yard: Instance? = nil
local flora: Instance? = nil
local woods: Instance? = nil
local folder: Folder
local rays = RaycastParams.new()
rays.FilterType = Enum.RaycastFilterType.Include
rays.IgnoreWater = false
local overlap = OverlapParams.new()
overlap.FilterType = Enum.RaycastFilterType.Include

local function pick<T>(list: { T }): T
	return list[rng:NextInteger(1, #list)]
end

local function inBenchmark(x: number, z: number): boolean
	local rect = Benchmark.CLEAR
	local dx, dz = x - Benchmark.CENTER.X, z - Benchmark.CENTER.Z
	return dx > rect.x0 - 10 and dx < rect.x1 + 10 and dz > rect.z0 - 10 and dz < rect.z1 + 10
end

-- What a ray straight down finds: the point, whether it's open ground, a road, or neither, and
-- what it's made of.
local function ground(x: number, z: number): (Vector3?, string, Enum.Material?)
	local hit = Workspace:Raycast(Vector3.new(x, 500, z), Vector3.new(0, -700, 0), rays)
	if hit == nil or hit.Material == Enum.Material.Water then
		return nil, "none", nil
	end
	if hit.Instance == Workspace.Terrain then
		return hit.Position, "terrain", hit.Material
	elseif ROAD[hit.Instance.Name] then
		return hit.Position, "road", hit.Material
	elseif GROUND[hit.Instance.Name] then
		return hit.Position, "walk", hit.Material
	end
	return nil, "none", nil
end

-- Nothing solid (a wall, a tree trunk, another prop) in a box over the spot.
local function roomy(at: Vector3, half: number, height: number?): boolean
	local tall = height or 8
	local box = CFrame.new(at + Vector3.new(0, tall / 2 + 0.7, 0))
	for _, part in Workspace:GetPartBoundsInBox(box, Vector3.new(half * 2, tall, half * 2), overlap) do
		if part.CanCollide and not GROUND[part.Name] then
			return false
		end
	end
	return true
end

local function allowed(x: number, z: number, radius: number): boolean
	return not Map.isReserved(x, z, radius + 6)
		and not Map.isWater(x, z, radius + 6)
		and not inBenchmark(x, z)
end

-- Open, level ground for something `half` studs across: returns where to stand it.
local function spot(
	x: number,
	z: number,
	half: number,
	kinds: { [string]: boolean },
	height: number?
): Vector3?
	if not allowed(x, z, half) then
		return nil
	end
	local at, kind = ground(x, z)
	if at == nil or not kinds[kind] then
		return nil
	end
	for _, offset in
		{
			Vector3.new(half, 0, 0),
			Vector3.new(-half, 0, 0),
			Vector3.new(0, 0, half),
			Vector3.new(0, 0, -half),
		}
	do
		local edge = ground(x + offset.X, z + offset.Z)
		if edge == nil or math.abs(edge.Y - at.Y) > math.max(1.6, half * 0.25) then
			return nil
		end
	end
	if not roomy(at, half, height) then
		return nil
	end
	return at
end

local OPEN = { terrain = true }
local PAVED = { road = true, walk = true, terrain = true }

local function tintSurface(model: Instance, partName: string, color: Color3)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Name == partName then
			local look = part:FindFirstChildOfClass("SurfaceAppearance")
			if look then
				look.Color = color
			else
				part.Color = color
			end
		end
	end
end

local function place(name: string, cframe: CFrame, scale: number?): Model?
	local source = kit:FindFirstChild(name)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	local model = source:Clone()
	if scale and scale ~= 1 then
		model:ScaleTo(scale)
	end
	model:PivotTo(cframe)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and CollectionService:HasTag(part, GlassConfig.TAG) then
			part.CollisionGroup = GlassConfig.GROUP -- car windows; groups aren't there at import
		end
	end
	for _, entry in Layout.COLLIDERS do
		if entry.asset == name then
			local part = Instance.new("Part")
			part.Name = "Collider"
			part.Anchored = true
			part.Transparency = 1
			part.CastShadow = false
			part.CanTouch = false
			part.Size = entry.size * (scale or 1)
			part.CFrame = cframe * CFrame.new(entry.position * (scale or 1))
			if entry.cover then
				CollectionService:AddTag(part, "CoverObject")
			end
			part.Parent = model
		end
	end
	if name == "TrashBags" then
		CollectionService:AddTag(model, "Flies") -- LifeController puts a swarm over it
	end
	model.Parent = folder
	return model
end

local function facing(at: Vector3, direction: Vector3): CFrame
	return CFrame.lookAlong(at, Vector3.new(direction.X, 0, direction.Z).Unit)
end

local function anyWay(at: Vector3): CFrame
	return CFrame.new(at) * CFrame.Angles(0, rng:NextNumber(0, TAU), 0)
end

-- A plant from the flora kit (real grass, weeds and bushes; nothing flat), standing at `at`.
local function grow(names: { string }, at: Vector3, scale: number): Model?
	local source = flora and flora:FindFirstChild(pick(names))
	if source == nil or not source:IsA("Model") then
		return nil
	end
	local model = source:Clone()
	model:ScaleTo(scale)
	model:PivotTo(anyWay(at))
	model.Parent = folder
	return model
end

-- Grass and weeds where dirt collects round something: what makes the benchmark street read.
local function plant(centre: Vector3, count: number, inner: number, outer: number)
	for _ = 1, count do
		local a = rng:NextNumber(0, TAU)
		local r = rng:NextNumber(inner, outer)
		local at = ground(centre.X + math.cos(a) * r, centre.Z + math.sin(a) * r)
		if at then
			grow(FillConfig.WEEDS, at, rng:NextNumber(0.8, 1.3))
		end
	end
end

-- Bushes along a house's front and weeds round its walls, on the ground, never the porch.
local function garden(house: Model)
	local frame = house:GetPivot()
	local tuning = FillConfig.GARDEN
	for _ = 1, tuning.bushes do
		local where = frame * Vector3.new(rng:NextNumber(-15, 15), 0, rng:NextNumber(-17, -14))
		local at, kind = ground(where.X, where.Z)
		if at and kind == "terrain" then
			grow(FillConfig.BUSHES, at, rng:NextNumber(0.8, 1.15))
		end
	end
	for _ = 1, tuning.weeds do
		local side = rng:NextInteger(1, 4)
		local offset = if side == 1
			then Vector3.new(rng:NextNumber(-17, 17), 0, 13.5)
			elseif side == 2 then Vector3.new(18, 0, rng:NextNumber(-12, 12))
			elseif side == 3 then Vector3.new(-18, 0, rng:NextNumber(-12, 12))
			else Vector3.new(rng:NextNumber(-17, 17), 0, -14)
		local where = frame * offset
		local at, kind = ground(where.X, where.Z)
		if at and kind == "terrain" then
			grow(FillConfig.WEEDS, at, rng:NextNumber(0.85, 1.25))
		end
	end
end

local function car(at: Vector3, heading: Vector3, wild: boolean?): Model?
	local roll = rng:NextNumber()
	local name = if roll < 0.5 then "Sedan" elseif roll < 0.78 then "SedanFlat" else "SedanBurnt"
	local model = place(name, facing(at, heading))
	if model then
		if name ~= "SedanBurnt" then
			tintSurface(model, "CarBody", pick(FillConfig.CAR_COLORS))
		end
		plant(at, if wild then rng:NextInteger(5, 9) else rng:NextInteger(2, 4), 3.5, 8.5)
	end
	return model
end

-- --- roads --------------------------------------------------------------------------------------

local function roadsIn(district: Instance): { Road }
	local roads = {}
	for _, part in district:GetDescendants() do
		if part:IsA("BasePart") and ROAD[part.Name] then
			local alongX = part.Size.X >= part.Size.Z
			local along = if alongX then Vector3.xAxis else Vector3.zAxis
			table.insert(roads, {
				part = part,
				centre = part.Position,
				along = along,
				across = if alongX then Vector3.zAxis else Vector3.xAxis,
				length = if alongX then part.Size.X else part.Size.Z,
				width = if alongX then part.Size.Z else part.Size.X,
			})
		end
	end
	table.sort(roads, function(a: Road, b: Road): boolean
		local ka = a.centre.X * 7.1 + a.centre.Z
		local kb = b.centre.X * 7.1 + b.centre.Z
		return ka < kb
	end)
	return roads
end

local function wire(a: Model, b: Model)
	local tuning = FillConfig.POLES
	local holderA = a:FindFirstChild("Collider")
	local holderB = b:FindFirstChild("Collider")
	if not (holderA and holderA:IsA("BasePart") and holderB and holderB:IsA("BasePart")) then
		return
	end
	local points = Layout.WIRES.Pole
	local pa, pb = a:GetPivot(), b:GetPivot()
	-- each pole's insulators come in the same order, so match them by side, not by index
	local flip = pa.RightVector:Dot(pb.RightVector) < 0
	for _, k in tuning.wires do
		local j = if flip then (if k <= 4 then 5 - k else 13 - k) else k
		local from = pa * points[k]
		local to = pb * points[j]
		local span = (to - from).Magnitude
		local sag = span * tuning.sag / 0.75
		local start = Instance.new("Attachment")
		start.Parent = holderA
		start.WorldCFrame = CFrame.fromMatrix(from, -Vector3.yAxis, Vector3.xAxis)
		local finish = Instance.new("Attachment")
		finish.Parent = holderB
		finish.WorldCFrame = CFrame.fromMatrix(to, -Vector3.yAxis, Vector3.xAxis)
		local beam = Instance.new("Beam")
		beam.Attachment0 = start
		beam.Attachment1 = finish
		beam.CurveSize0 = sag
		beam.CurveSize1 = -sag
		beam.Width0 = tuning.wireWidth
		beam.Width1 = tuning.wireWidth
		beam.FaceCamera = true
		beam.Segments = 12
		beam.Color = ColorSequence.new(tuning.wireColor)
		beam.LightInfluence = 1
		beam.Transparency = NumberSequence.new(0)
		beam.Parent = holderA
	end
end

local function poleLine(road: Road, side: number)
	local tuning = FillConfig.POLES
	local prev: Model? = nil
	local t = -road.length / 2 + tuning.spacing / 2
	while t < road.length / 2 - 10 do
		breathe()
		local base = road.centre
			+ road.along * (t + rng:NextNumber(-tuning.jitter, tuning.jitter))
			+ road.across * side * (road.width / 2 + tuning.offset)
		local at = spot(base.X, base.Z, 1.4, { terrain = true, walk = true }, 30)
		local pole: Model? = nil
		if at then
			local frame = facing(at, road.along)
				* CFrame.Angles(rng:NextNumber(-0.025, 0.025), 0, rng:NextNumber(-0.025, 0.025))
			pole = place("Pole", frame)
			if pole and prev then
				wire(prev, pole)
			end
		end
		prev = pole -- a gap (a crossing, a building in the way) breaks the line
		t += tuning.spacing
	end
end

local function wrecks(road: Road, perThousand: number, jam: number)
	local count = math.floor(road.length / 1000 * perThousand + rng:NextNumber())
	for _ = 1, count do
		breathe()
		local t = rng:NextNumber(-road.length / 2 + 30, road.length / 2 - 30)
		local lane = rng:NextNumber(-road.width / 4, road.width / 4)
		local heading = road.along * (if rng:NextNumber() < 0.5 then 1 else -1)
		local cars = if rng:NextNumber() < jam then rng:NextInteger(3, 5) else 1
		for k = 0, cars - 1 do
			local base = road.centre
				+ road.along * (t + k * rng:NextNumber(15.5, 18) * heading:Dot(road.along))
				+ road.across * lane
			local turned = (
				CFrame.Angles(0, rng:NextNumber(-0.35, 0.35) * (if cars > 1 then 0.5 else 1.4), 0) * heading
			)
			local at = spot(base.X, base.Z, 4, PAVED, 5)
			if at then
				car(at, turned)
			end
		end
	end
end

-- What lies along a suburb road (Assets.Yard): puddles in the gutter, paper blown against the
-- kerb, the odd crowd barrier left behind, a stop sign at the junctions, a speed sign.
local function yardPiece(name: string, cframe: CFrame): Model?
	local source = yard and yard:FindFirstChild(name)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	local model = source:Clone()
	model:PivotTo(cframe)
	model.Parent = folder
	return model
end

local function streetLife(road: Road, tuning: { [string]: any })
	local half = road.width / 2
	local t = -road.length / 2 + tuning.step / 2
	while t < road.length / 2 - 10 do
		breathe()
		for _, side in { -1, 1 } do
			local base = road.centre + road.along * (t + rng:NextNumber(-8, 8))
			if rng:NextNumber() < tuning.puddles then
				local p = base + road.across * side * (half - rng:NextNumber(2.5, 5))
				local at = spot(p.X, p.Z, 2, PAVED, 3)
				if at then
					yardPiece(if rng:NextNumber() < 0.5 then "Puddle" else "PuddleSmall", anyWay(at))
				end
			end
			if rng:NextNumber() < tuning.litter then
				local p = base + road.across * side * (half + rng:NextNumber(0.5, 2.5))
				local at = ground(p.X, p.Z)
				if at then
					yardPiece("Litter", facing(at, road.along))
				end
			end
			if rng:NextNumber() < tuning.barriers then
				local p = base + road.across * side * (half + 1.5)
				local at = ground(p.X, p.Z)
				if at and roomy(at, 4, 4) then
					yardPiece(
						"CrowdBarrier",
						facing(at, road.across) * CFrame.Angles(0, rng:NextNumber(-0.3, 0.3), 0)
					)
				end
			end
		end
		t += tuning.step
	end
	for _, sign in { -1, 1 } do
		if rng:NextNumber() < tuning.signs then
			local p = road.centre
				+ road.along * sign * (road.length / 2 - 8)
				+ road.across * sign * (half + 2.5)
			local at = ground(p.X, p.Z)
			if at and roomy(at, 1, 6) then
				yardPiece(
					if rng:NextNumber() < 0.2 then "SignLean" else "SignStop",
					facing(at, -road.along * sign)
				)
			end
		end
	end
	if rng:NextNumber() < tuning.speed then
		local side = if rng:NextNumber() < 0.5 then -1 else 1
		local p = road.centre
			+ road.along * rng:NextNumber(-road.length / 3, road.length / 3)
			+ road.across * side * (half + 2.5)
		local at = ground(p.X, p.Z)
		if at and roomy(at, 1, 6) then
			yardPiece("SignSpeed", facing(at, road.along * side))
		end
	end
end

-- Barriers staggered across the road into a chicane, sandbags, a burnt-out car shoved aside,
-- razor wire along the shoulder, and the rubbish a manned post leaves.
local function checkpoint(road: Road, t: number)
	local centre = road.centre + road.along * t
	local half = road.width / 2
	local across = road.across
	for k, offset in { -half + 6.5, half - 6.5 } do
		local at = ground(
			(centre + across * offset + road.along * (k * 7 - 10)).X,
			(centre + across * offset + road.along * (k * 7 - 10)).Z
		)
		if at and roomy(at, 3, 4) then
			place("Barrier", facing(at, road.along) * CFrame.Angles(0, rng:NextNumber(-0.08, 0.08), 0))
		end
	end
	for _, side in { -1, 1 } do
		local base = centre + across * side * (half + 4) + road.along * rng:NextNumber(-6, 6)
		local at = ground(base.X, base.Z)
		if at and roomy(at, 4, 4) then
			place(if rng:NextNumber() < 0.6 then "Sandbags" else "Barrier", facing(at, road.along))
			plant(at, 3, 4, 9)
		end
		local fence = centre + across * side * (half + 9) + road.along * rng:NextNumber(14, 22)
		local fat = ground(fence.X, fence.Z)
		if fat and roomy(fat, 4, 8) then
			place("FenceRazor", facing(fat, across))
		end
	end
	local wreck = centre + across * (half - 5) * (if rng:NextNumber() < 0.5 then 1 else -1) + road.along * 24
	local wat = ground(wreck.X, wreck.Z)
	if wat and roomy(wat, 5, 4) then
		local burnt =
			place("SedanBurnt", facing(wat, (CFrame.Angles(0, rng:NextNumber(0.6, 1.1), 0) * road.along)))
		if burnt then
			plant(wat, 5, 3.5, 8)
		end
	end
	for _, name in { "Tires", "TrashBags", "Boxes", "Pallets" } do
		local base = centre
			+ across * rng:NextNumber(-half - 8, half + 8)
			+ road.along * rng:NextNumber(-18, -6)
		local at = ground(base.X, base.Z)
		if at and roomy(at, 2.5, 4) then
			place(name, anyWay(at))
		end
	end
end

-- --- open ground ----------------------------------------------------------------------------------

local function randomIn(rect: Rect, margin: number): (number, number)
	return rng:NextNumber(rect.x0 + margin, rect.x1 - margin),
		rng:NextNumber(rect.z0 + margin, rect.z1 - margin)
end

local function camp(rect: Rect): boolean
	for _ = 1, 40 do
		local x, z = randomIn(rect, 60)
		local centre = spot(x, z, 13, OPEN, 9)
		if centre then
			local fire = place("FireRing", anyWay(centre))
			if fire then
				local smoke = Instance.new("ParticleEmitter")
				smoke.Texture = "rbxasset://textures/particles/smoke_main.dds"
				smoke.Rate = 2.5
				smoke.Lifetime = NumberRange.new(5, 8)
				smoke.Speed = NumberRange.new(2, 3.5)
				smoke.SpreadAngle = Vector2.new(12, 12)
				smoke.Size = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 1.2),
					NumberSequenceKeypoint.new(1, 7),
				})
				smoke.Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 0.55),
					NumberSequenceKeypoint.new(1, 1),
				})
				smoke.Color = ColorSequence.new(Color3.fromRGB(150, 148, 144))
				smoke.LightInfluence = 1
				smoke.Acceleration = Vector3.new(1.2, 0.6, 0.4)
				local holder = Instance.new("Attachment")
				holder.Position = Vector3.new(0, 0.4, 0)
				local base = Instance.new("Part")
				base.Name = "Smoke"
				base.Anchored = true
				base.CanCollide = false
				base.CanQuery = false
				base.CanTouch = false
				base.Transparency = 1
				base.Size = Vector3.new(1, 1, 1)
				base.CFrame = CFrame.new(centre)
				holder.Parent = base
				smoke.Parent = holder
				base.Parent = fire
			end
			local turn = rng:NextNumber(0, TAU)
			local function around(name: string, angle: number, radius: number, face: boolean, color: Color3?)
				local a = turn + angle
				local x2, z2 = centre.X + math.cos(a) * radius, centre.Z + math.sin(a) * radius
				local at = ground(x2, z2)
				if at and roomy(at, 2.5, 4) then
					local frame = if face then facing(at, centre - at) else anyWay(at)
					local model = place(name, frame)
					if model and color then
						tintSurface(model, if name == "Tent" then "Tarp" else "Canvas", color)
					end
				end
			end
			around("Tent", 0, 8, true, pick(FillConfig.TENT_COLORS))
			if rng:NextNumber() < 0.6 then
				around("Tent", 1.3, 8.5, true, pick(FillConfig.TENT_COLORS))
			end
			around("Tarp", math.pi, 9, true, pick(FillConfig.TARP_COLORS))
			around("Boxes", 2.2, 6, false)
			around("TrashBags", 4.0, 10, false)
			if rng:NextNumber() < 0.5 then
				around("Pallets", 5.1, 10.5, false)
			end
			if rng:NextNumber() < 0.4 then
				around("Tires", 0.7, 12, false)
			end
			plant(centre, 10, 12, 18)
			return true
		end
	end
	return false
end

local DUMPS = {
	{ "Couch", "TrashBags" },
	{ "Mattress", "TrashBags", "Boxes" },
	{ "Cart", "TrashBags" },
	{ "Tires" },
	{ "Pallets", "Boxes" },
	{ "Couch", "Mattress" },
	{ "TrashBags", "Boxes" },
	{ "Cart" },
}

local function dump(rect: Rect, kinds: { [string]: boolean })
	for _ = 1, 12 do
		local x, z = randomIn(rect, 30)
		local centre = spot(x, z, 4.5, kinds, 5)
		if centre then
			for k, name in pick(DUMPS) do
				local a = rng:NextNumber(0, TAU)
				local at = if k == 1
					then centre
					else ground(centre.X + math.cos(a) * 4.5, centre.Z + math.sin(a) * 4.5)
				if at and (k == 1 or roomy(at, 2.2, 4)) then
					local frame = anyWay(at)
					if name == "Cart" and rng:NextNumber() < 0.45 then
						frame *= CFrame.new(0, 0.9, 0) * CFrame.Angles(0, 0, math.rad(rng:NextNumber(80, 95)))
					end
					place(name, frame)
				end
			end
			plant(centre, rng:NextInteger(3, 6), 3, 8)
			return
		end
	end
end

local function fenceRun(rect: Rect, kind: "Wood" | "Chain", razor: number)
	local span = if kind == "Wood" then 8 else 10
	for _ = 1, 12 do
		local x, z = randomIn(rect, 40)
		local direction = if rng:NextNumber() < 0.5 then Vector3.xAxis else Vector3.zAxis
		local segments = rng:NextInteger(3, 8)
		local gap = rng:NextInteger(1, segments)
		local start = Vector3.new(x, 0, z)
		local first = spot(x, z, 3, OPEN, 8)
		if first then
			local topped = kind == "Chain" and rng:NextNumber() < razor
			for k = 1, segments do
				if k ~= gap then
					local base = start + direction * (k - 1) * span
					local at = spot(base.X, base.Z, 2.5, OPEN, 8)
					if at == nil then
						break
					end
					local name = if kind == "Wood"
						then "FenceWood"
						elseif rng:NextNumber() < 0.15 then "FenceChainBent"
						elseif topped then "FenceRazor"
						else "FenceChain"
					place(
						name,
						facing(at, Vector3.new(-direction.Z, 0, direction.X))
							* CFrame.Angles(0, 0, rng:NextNumber(-0.02, 0.02))
					)
					if rng:NextNumber() < 0.5 then
						plant(at, 2, 1, 4)
					end
				end
			end
			return
		end
	end
end

local function offRoadWreck(rect: Rect)
	for _ = 1, 12 do
		local x, z = randomIn(rect, 30)
		local at = spot(x, z, 5, OPEN, 5)
		if at then
			car(at, Vector3.new(math.cos(rng:NextNumber(0, TAU)), 0, math.sin(rng:NextNumber(0, TAU))), true)
			return
		end
	end
end

-- --- trees ------------------------------------------------------------------------------------------

type Tree = FillConfig.Tree

-- Where a tree takes root: soft ground, not rock, paving or sand. A sidewalk too, beside a road,
-- where the roots have lifted the slabs.
local SOIL: { [Enum.Material]: boolean } = {
	[Enum.Material.Grass] = true,
	[Enum.Material.LeafyGrass] = true,
	[Enum.Material.Mud] = true,
	[Enum.Material.Ground] = true,
}
local CROWN_FROM = 14 -- studs up: the crown must clear walls and other crowns from here
local TRUNKS: { [string]: number } = {}
for _, entry in Wild.SCATTER do
	if entry.trunk then
		TRUNKS[entry.model] = entry.trunk
	end
end
local extents: { [string]: Vector3 } = {}
local grove: Folder

local function weighted(kinds: { Tree }): Tree
	local total = 0
	for _, kind in kinds do
		total += kind.weight
	end
	local roll = rng:NextNumber(0, total)
	for _, kind in kinds do
		roll -= kind.weight
		if roll <= 0 then
			return kind
		end
	end
	return kinds[#kinds]
end

-- Nothing solid where the crown spreads: no wall, roof, bridge or another tree's trunk.
local function crownClear(at: Vector3, size: Vector3): boolean
	local top = size.Y * 0.9
	if top <= CROWN_FROM then
		return true
	end
	local box = CFrame.new(at + Vector3.new(0, (CROWN_FROM + top) / 2, 0))
	local span = Vector3.new(size.X * 0.6, top - CROWN_FROM, size.Z * 0.6)
	for _, part in Workspace:GetPartBoundsInBox(box, span, overlap) do
		if part.CanCollide then
			return false
		end
	end
	return true
end

local function trunkCollider(at: Vector3, width: number)
	local part = Instance.new("Part")
	part.Name = "TrunkCollider"
	part.Shape = Enum.PartType.Cylinder
	part.Anchored = true
	part.Transparency = 1
	part.CastShadow = false
	part.CanTouch = false
	part.Size = Vector3.new(30, width, width)
	part.CFrame = CFrame.new(at + Vector3.new(0, 15, 0)) * CFrame.Angles(0, 0, math.rad(90))
	part.Parent = grove
end

-- A tree from `kinds` at (x, z), on soil (or a sidewalk when `paved`), with room for its trunk
-- and its crown clear of walls, weeds round its foot. Whether it grew.
local function tree(x: number, z: number, kinds: { Tree }, paved: boolean): boolean
	local kind = weighted(kinds)
	local from = if kind.kit == "Wild" then woods else flora
	local source = from and from:FindFirstChild(kind.name)
	if source == nil or not source:IsA("Model") then
		return false
	end
	local _, surface, material = ground(x, z)
	if not (surface == "terrain" and material and SOIL[material] or paved and surface == "walk") then
		return false
	end
	local at = spot(x, z, 4, if paved then PAVED else OPEN, 30)
	if at == nil then
		return false
	end
	local key = kind.kit .. "/" .. kind.name
	local size: Vector3 = extents[key] or source:GetExtentsSize()
	extents[key] = size
	local scale = rng:NextNumber(kind.scale[1], kind.scale[2])
	if not crownClear(at, size * scale) then
		return false
	end
	local model = source:Clone()
	model:ScaleTo(scale)
	model:PivotTo(CFrame.new(at - Vector3.new(0, 0.25, 0)) * CFrame.Angles(0, rng:NextNumber(0, TAU), 0))
	model.Parent = grove
	local trunk = TRUNKS[kind.name]
	if trunk then
		trunkCollider(at, trunk * scale)
		plant(at, rng:NextInteger(3, 6), 2, 7)
	else
		plant(at, rng:NextInteger(1, 3), 1.5, 4)
	end
	return true
end

-- Trees down a district's road verges, then in its open lots, up to FillConfig.TREE_CAP.
local function forest(rect: Rect, roads: { Road }, trees: { verge: number?, lots: number, kinds: { Tree } })
	local planted = 0
	local verge = trees.verge
	if verge then
		for _, road in roads do
			breathe()
			for _, at in RoadGrowth.vergeTrees(road.length, verge, rng) do
				if planted >= FillConfig.TREE_CAP then
					return
				end
				local p = road.centre
					+ road.along * at.along
					+ road.across * at.side * (road.width / 2 + at.out)
				if tree(p.X, p.Z, trees.kinds, true) then
					planted += 1
				end
			end
		end
	end
	for _ = 1, trees.lots do
		breathe()
		for _ = 1, 6 do
			if planted >= FillConfig.TREE_CAP then
				return
			end
			local x, z = randomIn(rect, 20)
			if tree(x, z, trees.kinds, false) then
				planted += 1
				break
			end
		end
	end
end

local function chance(count: number): number
	return math.floor(count + rng:NextNumber())
end

function Fill.build(map: Instance)
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local source = assets and assets:FindFirstChild("StreetKit")
	if not FillConfig.ENABLED or source == nil then
		return
	end
	kit = source
	flora = (assets :: Instance):FindFirstChild("Flora")
	yard = (assets :: Instance):FindFirstChild("Yard")
	woods = (assets :: Instance):FindFirstChild("Wild")
	folder = Instance.new("Folder")
	folder.Name = "Fill"
	folder.Parent = map
	grove = Instance.new("Folder")
	grove.Name = "Trees"
	grove.Parent = folder
	rays.FilterDescendantsInstances = { map, Workspace.Terrain }
	overlap.FilterDescendantsInstances = { map }
	for _, district in Map.DISTRICTS do
		local tuning = FillConfig.STYLES[district.style]
		local parent = map:FindFirstChild(district.id)
		if tuning == nil or parent == nil then
			continue
		end
		local rect = district.rect
		local roads = roadsIn(parent)
		for index, road in roads do
			breathe()
			if tuning.poles and index % FillConfig.POLES.lineEvery == 0 or (tuning.poles and #roads <= 2) then
				poleLine(road, if index % 4 < 2 then 1 else -1)
			end
			if tuning.wrecks > 0 then
				wrecks(road, tuning.wrecks, tuning.jam)
			end
			if tuning.street and yard then
				streetLife(road, tuning.street)
			end
			if tuning.checkpoints > 0 and road.length > 600 then
				if #roads <= 2 then
					for _ = 1, chance(tuning.checkpoints) do
						checkpoint(road, rng:NextNumber(-road.length / 2 + 200, road.length / 2 - 200))
					end
				else
					for _, sign in { -1, 1 } do
						local tip = road.centre + road.along * sign * road.length / 2
						local onBorder = math.abs(tip.X) < Map.HALF - 50 and math.abs(tip.Z) < Map.HALF - 50
						if onBorder and rng:NextNumber() < tuning.checkpoints * 0.25 then
							checkpoint(road, sign * (road.length / 2 - 60))
						end
					end
				end
			end
		end
		for _ = 1, tuning.camps do
			breathe()
			camp(rect)
		end
		local dumpKinds = if district.style == "Suburbs" or district.style == "Forest" then OPEN else PAVED
		for _ = 1, tuning.dumps do
			breathe()
			dump(rect, dumpKinds)
		end
		for _ = 1, tuning.fences do
			breathe()
			fenceRun(rect, tuning.fence, tuning.razor)
		end
		for _ = 1, tuning.wrecksOffRoad do
			breathe()
			offRoadWreck(rect)
		end
		if flora then
			for _, child in parent:GetDescendants() do
				if child.Name == "House" and child:IsA("Model") then
					breathe()
					garden(child)
				end
			end
		end
	end
	-- trees last, over everything else, so they keep clear of it (and the props' own layout
	-- doesn't shift with them)
	if woods or flora then
		for _, district in Map.DISTRICTS do
			local tuning = FillConfig.STYLES[district.style]
			local parent = map:FindFirstChild(district.id)
			if tuning and tuning.trees and parent then
				forest(district.rect, roadsIn(parent), tuning.trees)
			end
		end
	end
end

return Fill
