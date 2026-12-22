--!strict
-- Greybox building blocks for the map generator: anchored parts with tags for
-- the systems that read the map as data (CoverObject, LootCrate, spawns...).
-- Everything sits on y = 0 ground unless given a base height. Pieces with a
-- Blender prop (cars, barriers, sandbags, containers, crates, trees) are dressed
-- by Dressing; the greybox part stays as the invisible collider.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GlassConfig = require(ReplicatedStorage.Shared.Config.Glass)
local NightLights = require(ReplicatedStorage.Shared.Config.NightLights)
local Roads = require(ReplicatedStorage.Shared.Config.Roads)
local Dressing = require(script.Parent.Dressing)

local Kit = {}

Kit.ASPHALT = Color3.fromRGB(235, 235, 235) -- over the AG_Asphalt variant
Kit.CONCRETE = Color3.fromRGB(122, 122, 116)
Kit.RUST = Color3.fromRGB(122, 74, 52)
Kit.STEEL = Color3.fromRGB(84, 92, 98)
Kit.OLIVE = Color3.fromRGB(86, 90, 58)
Kit.WHITE = Color3.fromRGB(214, 214, 206)
Kit.LEAF = Color3.fromRGB(70, 96, 54)
Kit.BARK = Color3.fromRGB(78, 60, 46)

local CAR_COLORS = {
	Color3.fromRGB(110, 40, 36),
	Color3.fromRGB(60, 72, 90),
	Color3.fromRGB(150, 150, 140),
	Color3.fromRGB(70, 80, 60),
	Color3.fromRGB(40, 40, 44),
}
local CONTAINER_COLORS = {
	Color3.fromRGB(150, 70, 44),
	Color3.fromRGB(46, 84, 120),
	Color3.fromRGB(70, 110, 70),
	Color3.fromRGB(170, 140, 60),
	Color3.fromRGB(120, 120, 120),
}

local MAX_PART = 2048 -- Roblox clamps larger part sizes, so long pieces are split

local function single(
	parent: Instance,
	name: string,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	material: Enum.Material?
): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = material or Enum.Material.Concrete
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Parent = parent
	return part
end

-- Anchored part; anything longer than MAX_PART on an axis is cut into equal
-- pieces (on every axis that needs it). `setup` runs on each piece, so
-- properties and tags apply to the whole thing. Returns the first piece.
function Kit.part(
	parent: Instance,
	name: string,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	material: Enum.Material?,
	setup: ((Part) -> ())?
): Part
	local longest = math.max(size.X, size.Y, size.Z)
	if longest <= MAX_PART then
		local part = single(parent, name, size, cframe, color, material)
		if setup then
			setup(part)
		end
		return part
	end
	local axis = if size.X == longest
		then Vector3.xAxis
		elseif size.Y == longest then Vector3.yAxis
		else Vector3.zAxis
	local count = math.ceil(longest / MAX_PART)
	local piece = longest / count
	local pieceSize = size - axis * (longest - piece)
	local first: Part? = nil
	for i = 0, count - 1 do
		local offset = axis * ((i + 0.5) * piece - longest / 2)
		local part = Kit.part(parent, name, pieceSize, cframe * CFrame.new(offset), color, material, setup)
		first = first or part
	end
	return first :: Part
end

-- Box standing on the ground (or on `base`), rotated `yaw` radians.
function Kit.box(
	parent: Instance,
	name: string,
	size: Vector3,
	x: number,
	z: number,
	color: Color3,
	material: Enum.Material?,
	yaw: number?,
	base: number?
): Part
	local cframe = CFrame.new(x, (base or 0) + size.Y / 2, z) * CFrame.Angles(0, yaw or 0, 0)
	return Kit.part(parent, name, size, cframe, color, material)
end

function Kit.tag(instance: Instance, tag: string): Instance
	CollectionService:AddTag(instance, tag)
	return instance
end

local ROAD_TOP = 0.6

-- The road's collider; RoadBed lays what's seen on it. `AlongX` tells RoadBed which way it runs.
function Kit.road(parent: Instance, x: number, z: number, length: number, width: number, alongX: boolean)
	local size = if alongX then Vector3.new(length, 0.6, width) else Vector3.new(width, 0.6, length)
	Kit.part(parent, "Road", size, CFrame.new(x, 0.3, z), Kit.ASPHALT, Enum.Material.Asphalt, function(road)
		road.MaterialVariant = "AG_Asphalt"
		road:SetAttribute("AlongX", alongX)
	end)
end

-- A strip of raised sidewalk, its top at `top`.
function Kit.sidewalk(parent: Instance, x: number, z: number, width: number, depth: number, top: number)
	local slab = Kit.part(
		parent,
		"Sidewalk",
		Vector3.new(width, top, depth),
		CFrame.new(x, top / 2, z),
		Color3.fromRGB(235, 232, 224),
		Enum.Material.Concrete
	)
	slab.MaterialVariant = "AG_Sidewalk"
	slab:AddTag(Roads.RAIN.tag) -- wet in the rain (WeatherController)
end

-- A clear, breakable sheet of glass (Config/Glass, GlassService).
function Kit.pane(parent: Instance, size: Vector3, cframe: CFrame): BasePart
	local look = GlassConfig.PANE
	-- not the Glass material: at this transparency it all but vanishes, with no sheen
	local pane = Kit.part(parent, "GlassPane", size, cframe, look.color, Enum.Material.SmoothPlastic)
	pane.Transparency = look.transparency
	pane.Reflectance = look.reflectance
	pane.CastShadow = false
	pane.CollisionGroup = GlassConfig.GROUP
	Kit.tag(pane, GlassConfig.TAG)
	return pane
end

-- Enterable shell: four walls with a doorway on the front (-Z local), an upper
-- floor slab with a stair ramp, and a roof. The doorway faces `yaw`.
function Kit.hollow(
	parent: Instance,
	size: Vector3,
	x: number,
	z: number,
	yaw: number,
	color: Color3,
	material: Enum.Material
): Model
	local model = Instance.new("Model")
	model.Name = "Shell"
	local origin = CFrame.new(x, 0, z) * CFrame.Angles(0, yaw, 0)
	local t = 1.5
	local w, h, d = size.X, size.Y, size.Z
	local door = 10
	local function wall(name: string, wallSize: Vector3, offset: Vector3)
		Kit.part(model, name, wallSize, origin * CFrame.new(offset), color, material)
	end
	-- A wall with real glazed windows on the ground floor: a foot and a head full
	-- length, piers between the openings, and a breakable pane in each (Config/Glass).
	local function glazed(name: string, length: number, center: Vector3, alongX: boolean)
		local window = GlassConfig.WINDOW
		local count = math.clamp(
			math.floor((length - window.margin) / (window.width + window.margin)),
			0,
			window.maxCount
		)
		local head = window.sill + window.height
		if count == 0 or h < head + 1 then
			local partSize = if alongX then Vector3.new(length, h, t) else Vector3.new(t, h, length)
			wall(name, partSize, center + Vector3.yAxis * h / 2)
			return
		end
		local function piece(suffix: string, a: number, b: number, y0: number, y1: number)
			if b - a > 0.05 and y1 - y0 > 0.05 then
				local mid = (a + b) / 2
				local partSize = if alongX
					then Vector3.new(b - a, y1 - y0, t)
					else Vector3.new(t, y1 - y0, b - a)
				local along = if alongX then Vector3.xAxis * mid else Vector3.zAxis * mid
				wall(name .. suffix, partSize, center + along + Vector3.yAxis * (y0 + y1) / 2)
			end
		end
		piece("Foot", -length / 2, length / 2, 0, window.sill)
		piece("Head", -length / 2, length / 2, head, h)
		local spacing = length / count
		local edge = -length / 2
		for k = 1, count do
			local middle = -length / 2 + (k - 0.5) * spacing
			piece("Pier", edge, middle - window.width / 2, window.sill, head)
			edge = middle + window.width / 2
			local along = if alongX then Vector3.xAxis * middle else Vector3.zAxis * middle
			local thin = GlassConfig.PANE.thickness
			local partSize = if alongX
				then Vector3.new(window.width, window.height, thin)
				else Vector3.new(thin, window.height, window.width)
			Kit.pane(
				model,
				partSize,
				origin * CFrame.new(center + along + Vector3.yAxis * (window.sill + head) / 2)
			)
		end
		piece("Pier", edge, length / 2, window.sill, head)
	end
	glazed("Back", w, Vector3.new(0, 0, d / 2 - t / 2), true)
	glazed("Left", d, Vector3.new(-w / 2 + t / 2, 0, 0), false)
	glazed("Right", d, Vector3.new(w / 2 - t / 2, 0, 0), false)
	local side = (w - door) / 2
	wall("FrontL", Vector3.new(side, h, t), Vector3.new(-w / 2 + side / 2, h / 2, -d / 2 + t / 2))
	wall("FrontR", Vector3.new(side, h, t), Vector3.new(w / 2 - side / 2, h / 2, -d / 2 + t / 2))
	wall("Lintel", Vector3.new(door, h - 12, t), Vector3.new(0, 12 + (h - 12) / 2, -d / 2 + t / 2))
	wall("Roof", Vector3.new(w, t, d), Vector3.new(0, h - t / 2, 0))
	if h >= 24 then
		-- upper floor over the back half, reached by a ramp along the left wall
		local floorY = math.floor(h / 2)
		wall("Floor2", Vector3.new(w - 2 * t, 1, d / 2), Vector3.new(0, floorY, d / 4))
		local run = math.min(d / 2 - 2, floorY * 1.6)
		local ramp = Kit.part(
			model,
			"Ramp",
			Vector3.new(6, 1, math.sqrt(run * run + floorY * floorY)),
			origin
				* CFrame.new(-w / 2 + t + 3, floorY / 2, -run / 2)
				* CFrame.Angles(-math.atan2(floorY, run), 0, 0),
			color,
			material
		)
		ramp.Name = "Ramp"
	end
	model.Parent = parent
	return model
end

-- A ladder up a building's wall to its roof: the front (-Z) unless `side` (local) says otherwise.
function Kit.ladder(parent: Instance, building: BasePart, side: Vector3?)
	local size = building.Size
	local dir = side or Vector3.new(0, 0, -1)
	local face = building.CFrame
		* CFrame.new(dir * (math.abs(dir.X) * size.X / 2 + math.abs(dir.Z) * size.Z / 2 + 1))
	local truss = Instance.new("TrussPart")
	truss.Name = "Ladder"
	truss.Anchored = true
	truss.Size = Vector3.new(2, size.Y, 2)
	truss.CFrame = face
	truss.Color = Kit.STEEL
	truss.Parent = parent
end

function Kit.car(parent: Instance, x: number, z: number, yaw: number, rng: Random)
	local car = Kit.box(
		parent,
		"CarWreck",
		Vector3.new(6.5, 4.6, 13),
		x,
		z,
		CAR_COLORS[rng:NextInteger(1, #CAR_COLORS)],
		Enum.Material.CorrodedMetal,
		yaw,
		ROAD_TOP
	)
	Kit.tag(car, "CoverObject")
	local model = if Dressing.chance(0.12)
		then "CarPolice"
		elseif Dressing.chance(0.35) then "CarWagon"
		else "CarSedan"
	Dressing.skin(car, model, car.Color)
end

function Kit.barrier(parent: Instance, x: number, z: number, yaw: number)
	local barrier =
		Kit.box(parent, "Barrier", Vector3.new(10, 4, 1.8), x, z, Kit.CONCRETE, Enum.Material.Concrete, yaw)
	Kit.tag(barrier, "CoverObject")
	Dressing.skin(barrier, "Barrier")
end

function Kit.sandbags(parent: Instance, x: number, z: number, yaw: number, base: number?)
	local bags = Kit.box(
		parent,
		"Sandbags",
		Vector3.new(9, 3.8, 2.4),
		x,
		z,
		Kit.OLIVE,
		Enum.Material.Fabric,
		yaw,
		base
	)
	Kit.tag(bags, "CoverObject")
	Dressing.skin(bags, "Sandbags")
end

function Kit.container(parent: Instance, x: number, z: number, yaw: number, rng: Random, base: number?): Part
	local box = Kit.box(
		parent,
		"Container",
		Vector3.new(8, 8.5, 20),
		x,
		z,
		CONTAINER_COLORS[rng:NextInteger(1, #CONTAINER_COLORS)],
		Enum.Material.CorrodedMetal,
		yaw,
		base
	)
	if (base or 0) == 0 then
		Kit.tag(box, "CoverObject")
	end
	Dressing.skin(box, "Container", box.Color)
	return box
end

-- Tree with a trunk collider; `forest` trees are mostly pines.
function Kit.tree(parent: Instance, position: Vector3, rng: Random, forest: boolean?)
	local height = rng:NextNumber(14, 30)
	local trunk = Kit.part(
		parent,
		"Trunk",
		Vector3.new(height, 1.6, 1.6),
		CFrame.new(position + Vector3.yAxis * height / 2) * CFrame.Angles(0, 0, math.rad(90)),
		Kit.BARK,
		Enum.Material.Wood
	)
	trunk.Shape = Enum.PartType.Cylinder
	local crown = rng:NextNumber(10, 18)
	if Dressing.tree(parent, position, height + crown * 0.7, forest == true) then
		trunk.Transparency = 1
		return
	end
	local leaves = Kit.part(
		parent,
		"Leaves",
		Vector3.new(crown, crown, crown),
		CFrame.new(position + Vector3.yAxis * (height + crown * 0.2)),
		Kit.LEAF,
		Enum.Material.Grass
	)
	leaves.Shape = Enum.PartType.Ball
	leaves.CanCollide = false
	leaves.CastShadow = true
end

function Kit.tank(parent: Instance, x: number, z: number, radius: number, height: number): Part
	local tank = Kit.part(
		parent,
		"Tank",
		Vector3.new(height, radius * 2, radius * 2),
		CFrame.new(x, height / 2, z) * CFrame.Angles(0, 0, math.rad(90)),
		Kit.WHITE,
		Enum.Material.Metal
	)
	tank.Shape = Enum.PartType.Cylinder
	return tank
end

-- A modelled landmark piece from Assets.Landmarks (assets/blender/scripts/build_landmarks.py),
-- placed on its origin. Each skins a greybox part that stays as its invisible collider; nil when
-- the kit isn't in the place (the greybox shows then).
function Kit.landmark(parent: Instance, name: string, at: CFrame): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local kit = assets and assets:FindFirstChild("Landmarks")
	local source = kit and kit:FindFirstChild(name)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	local model = source:Clone()
	model:PivotTo(at)
	model.Parent = parent
	return model
end

-- A piece of the military kit (Assets.Military, assets/blender/scripts/build_military.py), placed
-- on its origin; nil when the kit isn't in the place.
function Kit.military(parent: Instance, name: string, at: CFrame): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local kit = assets and assets:FindFirstChild("Military")
	local source = kit and kit:FindFirstChild(name)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	local model = source:Clone()
	model:PivotTo(at)
	model.Parent = parent
	return model
end

-- A piece of any imported kit (ReplicatedStorage.Assets.<kitName>), placed on its origin; nil
-- when the kit isn't in the place.
function Kit.asset(parent: Instance, kitName: string, name: string, at: CFrame): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local kit = assets and assets:FindFirstChild(kitName)
	local source = kit and kit:FindFirstChild(name)
	if source == nil or not source:IsA("Model") then
		return nil
	end
	local model = source:Clone()
	model:PivotTo(at)
	model.Parent = parent
	return model
end

-- An invisible collider for a modelled piece.
function Kit.collider(parent: Instance, name: string, size: Vector3, cframe: CFrame): Part
	local part = Kit.part(parent, name, size, cframe, Kit.CONCRETE, Enum.Material.Concrete)
	part.Transparency = 1
	part.CastShadow = false
	return part
end

-- A four-cell Hesco barrier (14.4 long on the frame's X), one collider, tagged cover. False when
-- the kit isn't in the place.
function Kit.hesco(parent: Instance, frame: CFrame): boolean
	if Kit.military(parent, "Hesco", frame) == nil then
		return false
	end
	Kit.tag(
		Kit.collider(parent, "Hesco", Vector3.new(14.4, 4.4, 3.6), frame * CFrame.new(0, 2.2, 0)),
		"CoverObject"
	)
	return true
end

-- A floodlight trailer at `frame`, its four lamps lit and aimed at `target`.
function Kit.lightTower(parent: Instance, frame: CFrame, target: Vector3): boolean
	local model = Kit.military(parent, "LightTower", frame)
	if model == nil then
		return false
	end
	Kit.collider(parent, "LightTrailer", Vector3.new(3, 2.8, 6), frame * CFrame.new(0, 1.4, 0))
	Kit.collider(parent, "LightMast", Vector3.new(0.5, 24, 0.5), frame * CFrame.new(0, 14, 0))
	local head = (frame * CFrame.new(0, 27.6, -0.8)).Position
	local holder = Instance.new("Part")
	holder.Name = "FloodBeam"
	holder.Anchored = true
	holder.CanCollide = false
	holder.CanQuery = false
	holder.CanTouch = false
	holder.Transparency = 1
	holder.Size = Vector3.new(0.2, 0.2, 0.2)
	holder.CFrame = CFrame.lookAt(head, target)
	local beam = Instance.new("SpotLight")
	beam.Face = Enum.NormalId.Front
	beam.Angle = 55
	beam.Range = NightLights.MAX_RANGE
	beam.Brightness = 3
	beam.Color = Color3.fromRGB(255, 236, 200)
	-- no shadows: a light inside a modelled kit piece (box collision hull) is otherwise snuffed out
	beam.Shadows = false
	beam:AddTag(NightLights.TAG)
	beam.Parent = holder
	holder.Parent = model
	return true
end

-- A militia watchtower (Assets.Landmarks.Watchtower) with its colliders: legs, the deck, the
-- sandbag parapet open at the ladder (local -X), and the ladder to climb. False when the kit
-- isn't in the place.
function Kit.watchtower(parent: Instance, frame: CFrame): boolean
	if Kit.landmark(parent, "Watchtower", frame) == nil then
		return false
	end
	for _, corner in
		{ Vector3.new(1, 0, 1), Vector3.new(-1, 0, 1), Vector3.new(1, 0, -1), Vector3.new(-1, 0, -1) }
	do
		Kit.collider(
			parent,
			"TowerLeg",
			Vector3.new(1, 21.4, 1),
			frame * CFrame.new(corner * 5.5 + Vector3.yAxis * 10.7)
		)
	end
	Kit.collider(parent, "TowerDeck", Vector3.new(12, 0.6, 12), frame * CFrame.new(0, 21.7, 0))
	for _, z in { -5.6, 5.6 } do
		Kit.collider(parent, "TowerParapet", Vector3.new(12.2, 2.7, 0.9), frame * CFrame.new(0, 23.35, z))
	end
	Kit.collider(parent, "TowerParapet", Vector3.new(0.9, 2.7, 12.2), frame * CFrame.new(5.6, 23.35, 0))
	for _, z in { -3.9, 3.9 } do
		Kit.collider(parent, "TowerParapet", Vector3.new(0.9, 2.7, 4.6), frame * CFrame.new(-5.6, 23.35, z))
	end
	local ladder = Instance.new("TrussPart")
	ladder.Name = "TowerLadder"
	ladder.Anchored = true
	ladder.Transparency = 1
	ladder.Size = Vector3.new(2, 24, 2)
	ladder.CFrame = frame * CFrame.new(-7, 12, 0)
	ladder.Parent = parent
	return true
end

-- House: box with a wedge roof; some are enterable shells.
function Kit.house(
	parent: Instance,
	x: number,
	z: number,
	yaw: number,
	rng: Random,
	color: Color3,
	hollow: boolean
)
	local width, depth, height = rng:NextNumber(24, 32), rng:NextNumber(20, 28), rng:NextNumber(12, 16)
	if hollow then
		Dressing.facadeShell(
			Kit.hollow(parent, Vector3.new(width, height, depth), x, z, yaw, color, Enum.Material.WoodPlanks),
			"Suburbs"
		)
	else
		local house = Kit.box(
			parent,
			"House",
			Vector3.new(width, height, depth),
			x,
			z,
			color,
			Enum.Material.WoodPlanks,
			yaw
		)
		Dressing.facade(house, "Suburbs")
		Dressing.weathering(house)
	end
	local roof = Instance.new("WedgePart")
	roof.Name = "Roof"
	roof.Anchored = true
	roof.Size = Vector3.new(width + 2, 7, depth / 2 + 1)
	roof.Color = Color3.fromRGB(80, 60, 50)
	roof.Material = Enum.Material.Slate
	local base = CFrame.new(x, height + 3.5, z) * CFrame.Angles(0, yaw, 0)
	roof.CFrame = base * CFrame.new(0, 0, -depth / 4)
	roof.Parent = parent
	local back = roof:Clone()
	back.CFrame = base * CFrame.new(0, 0, depth / 4) * CFrame.Angles(0, math.pi, 0)
	back.Parent = parent
	local body = CFrame.new(x, height / 2, z) * CFrame.Angles(0, yaw, 0)
	Dressing.building(parent, body, Vector3.new(width, height, depth), 1.4, false)
end

-- Searchable supply crate (LootService).
function Kit.crate(parent: Instance, x: number, z: number, yaw: number, base: number?)
	local crate =
		Kit.box(parent, "SupplyCrate", Vector3.new(4, 3, 3), x, z, Kit.OLIVE, Enum.Material.Wood, yaw, base)
	Kit.tag(crate, "LootCrate")
	Dressing.skin(crate, "Crate")
end

-- Invisible, non-colliding marker part (spawns, giver spots, zones); `setup`
-- runs on every piece of a large one.
function Kit.marker(
	parent: Instance,
	name: string,
	size: Vector3,
	cframe: CFrame,
	setup: ((Part) -> ())?
): Part
	return Kit.part(
		parent,
		name,
		size,
		cframe,
		Color3.new(1, 1, 1),
		Enum.Material.SmoothPlastic,
		function(part: Part)
			part.Transparency = 1
			part.CanCollide = false
			part.CanQuery = false
			part.CanTouch = false
			if setup then
				setup(part)
			end
		end
	)
end

return Kit
