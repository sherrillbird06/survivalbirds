--!strict
-- What the years did to a town house and its yard (Config/TownYard), after the user's reference
-- of a white house going under ivy at dusk: ivy climbing most of its walls and spilling off the
-- eaves, bushes grown up against it, a dead tree, rocks and rubble in the grass and, now and
-- then, somebody's fire still burning out front. Pieces come from the kits already in the place
-- (CityDressing's ivy, Wild's snags and rocks, Flora's bushes, StreetKit's fire ring). Every
-- choice comes from a Random of the house's own spot, so nothing else on the map moves.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.TownYard)
local TownLayout = require(ReplicatedStorage.Shared.Config.TownLayout)

local TownYard = {}

local heights: { [string]: number } = {}

local function template(kitName: string, name: string): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local kit = assets and assets:FindFirstChild(kitName)
	local model = kit and kit:FindFirstChild(name)
	return if model and model:IsA("Model") then model else nil
end

local function heightOf(kitName: string, name: string): number
	local key = kitName .. "/" .. name
	local known = heights[key]
	if known then
		return known
	end
	local source = template(kitName, name)
	local height = if source then source:GetExtentsSize().Y else 1
	heights[key] = height
	return height
end

local function put(parent: Instance, kitName: string, name: string, frame: CFrame, scale: number?): Model?
	local source = template(kitName, name)
	if source == nil then
		return nil
	end
	local model = source:Clone()
	if scale and math.abs(scale - 1) > 0.01 then
		model:ScaleTo(scale)
	end
	model:PivotTo(frame)
	model.Parent = parent
	return model
end

local function solid(parent: Instance, size: Vector3, at: CFrame)
	local part = Instance.new("Part")
	part.Name = "Collider"
	part.Anchored = true
	part.Transparency = 1
	part.CastShadow = false
	part.CanTouch = false
	part.Size = size
	part.CFrame = at
	part.Parent = parent
end

type Wall = { foot: Vector3, normal: Vector3, across: Vector3, width: number, gable: boolean, door: number? }

-- The house's four walls in its own frame (front to -Z): the foot of each at its middle, its
-- outward normal, the direction along it, and where its door is along it (if it has one).
local function walls(kind: string): { Wall }
	local info = TownLayout.HOUSES[kind]
	local w, d = info.half.X, info.half.Z
	return {
		{
			foot = Vector3.new(0, 0, -d),
			normal = Vector3.new(0, 0, -1),
			across = Vector3.xAxis,
			width = 2 * w,
			gable = false,
			door = info.front.X,
		},
		{
			foot = Vector3.new(0, 0, d),
			normal = Vector3.zAxis,
			across = Vector3.xAxis,
			width = 2 * w,
			gable = false,
			door = info.back.X,
		},
		{
			foot = Vector3.new(-w, 0, 0),
			normal = -Vector3.xAxis,
			across = Vector3.zAxis,
			width = 2 * d,
			gable = true,
		},
		{
			foot = Vector3.new(w, 0, 0),
			normal = Vector3.xAxis,
			across = Vector3.zAxis,
			width = 2 * d,
			gable = true,
		},
	}
end

-- A fire in its ring: flames, a little smoke and a warm light that carries across the yard.
local function fire(parent: Instance, at: CFrame)
	local ring = put(parent, "StreetKit", "FireRing", at)
	local base = Instance.new("Part")
	base.Name = "Fire"
	base.Anchored = true
	base.CanCollide = false
	base.CanQuery = false
	base.CanTouch = false
	base.Transparency = 1
	base.Size = Vector3.new(1, 1, 1)
	base.CFrame = at * CFrame.new(0, 0.8, 0)
	local holder = Instance.new("Attachment")
	holder.Parent = base
	local tuning = Config.FIRE
	local flames = Instance.new("ParticleEmitter")
	flames.Name = "Flames"
	flames.Texture = "rbxasset://textures/particles/fire_main.dds"
	flames.Rate = 22
	flames.Lifetime = NumberRange.new(0.5, 1.0)
	flames.Speed = NumberRange.new(2.5, 4.5)
	flames.SpreadAngle = Vector2.new(14, 14)
	flames.Rotation = NumberRange.new(0, 360)
	flames.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1.5),
		NumberSequenceKeypoint.new(0.5, 1.1),
		NumberSequenceKeypoint.new(1, 0.2),
	})
	flames.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.3),
		NumberSequenceKeypoint.new(0.7, 0.5),
		NumberSequenceKeypoint.new(1, 1),
	})
	flames.Color = ColorSequence.new(Color3.fromRGB(255, 196, 110), Color3.fromRGB(226, 96, 38))
	flames.LightEmission = 0.9
	flames.LightInfluence = 0
	flames.Parent = holder
	local smoke = Instance.new("ParticleEmitter")
	smoke.Name = "Smoke"
	smoke.Texture = "rbxasset://textures/particles/smoke_main.dds"
	smoke.Rate = 2
	smoke.Lifetime = NumberRange.new(4, 7)
	smoke.Speed = NumberRange.new(2, 3.5)
	smoke.SpreadAngle = Vector2.new(10, 10)
	smoke.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(1, 6) })
	smoke.Transparency =
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.6), NumberSequenceKeypoint.new(1, 1) })
	smoke.Color = ColorSequence.new(Color3.fromRGB(120, 120, 122))
	smoke.LightInfluence = 1
	smoke.Acceleration = Vector3.new(1.2, 0.6, 0.4)
	smoke.Parent = holder
	local light = Instance.new("PointLight")
	light.Color = tuning.color
	light.Brightness = tuning.brightness
	light.Range = tuning.range
	light.Shadows = false
	light.Parent = holder
	base.Parent = ring or parent
end

-- Dresses a placed house (`parent` is its model) of `kind` standing at `frame`.
function TownYard.dress(parent: Instance, kind: string, frame: CFrame)
	local info = TownLayout.HOUSES[kind]
	if info == nil then
		return
	end
	local rng = Random.new(math.floor(frame.Position.X * 17 + frame.Position.Z * 5 + 911))
	local sides = walls(kind)
	local top = info.half.Y
	local w, d = info.half.X, info.half.Z

	local function clearOfDoor(wall: Wall, along: number, spread: number): boolean
		return wall.door == nil or math.abs(along - wall.door) > spread
	end
	local function world(wall: Wall, along: number, out: number, up: number): (Vector3, Vector3)
		local at = wall.foot + wall.across * along + wall.normal * out + Vector3.yAxis * up
		return frame * at, frame:VectorToWorldSpace(wall.normal)
	end

	-- ivy climbing the walls
	local ivy = Config.IVY
	if rng:NextNumber() < ivy.chance then
		local function climb(wall: Wall, along: number)
			local name = ivy.rise[rng:NextInteger(1, #ivy.rise)]
			-- up to the eaves on the long sides, on up the gable on the ends
			local limit = if wall.gable then top + d * 0.5 else top + 0.5
			local scale = math.min(1.25, limit / heightOf("CityDressing", name)) * rng:NextNumber(0.8, 1)
			local at, normal = world(wall, along, 0.08, 0)
			put(parent, "CityDressing", name, CFrame.lookAt(at, at + normal), scale)
		end
		-- the street face first: a patch each side of the door
		local front = sides[1]
		for _, side in { -1, 1 } do
			local along = (front.door or 0) + side * rng:NextNumber(9, front.width * 0.42)
			if rng:NextNumber() < ivy.front and math.abs(along) < front.width * 0.46 then
				climb(front, along)
			end
		end
		for _ = 1, rng:NextInteger(ivy.count[1], ivy.count[2]) do
			local wall = sides[rng:NextInteger(1, #sides)]
			local along = rng:NextNumber(-wall.width * 0.42, wall.width * 0.42)
			if clearOfDoor(wall, along, 8) then
				climb(wall, along)
			end
		end
		for _ = 1, rng:NextInteger(0, ivy.hanging) do
			local wall = sides[rng:NextInteger(1, 2)] -- the eaves are on the long sides
			local along = rng:NextNumber(-wall.width * 0.38, wall.width * 0.38)
			local at, normal = world(wall, along, 1.3, top - 0.4)
			put(
				parent,
				"CityDressing",
				ivy.hang[rng:NextInteger(1, #ivy.hang)],
				CFrame.lookAt(at, at + normal),
				rng:NextNumber(0.6, 0.85)
			)
		end
	end

	-- bushes grown up against the walls
	local bushes = Config.BUSHES
	for _ = 1, rng:NextInteger(bushes.count[1], bushes.count[2]) do
		local wall = sides[rng:NextInteger(1, #sides)]
		local along = rng:NextNumber(-wall.width * 0.46, wall.width * 0.46)
		if clearOfDoor(wall, along, 5) then
			local at = world(wall, along, rng:NextNumber(1.6, 3.2), 0)
			put(
				parent,
				"Flora",
				bushes.names[rng:NextInteger(1, #bushes.names)],
				CFrame.new(at) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0),
				rng:NextNumber(bushes.scale[1], bushes.scale[2])
			)
		end
	end

	-- the yards: front (-Z) to the fence, back a little way into the garden; clear of the path
	local function yardSpot(): Vector3
		local front = rng:NextNumber() < 0.6
		local x = rng:NextNumber(-w + 1, w - 1)
		if front and math.abs(x - info.front.X) < 5 then
			x += if x < info.front.X then -5 else 5
		end
		local z = if front then -d - rng:NextNumber(3.5, 8) else d + rng:NextNumber(4, 13)
		return Vector3.new(x, 0, z)
	end

	local tree = Config.DEAD_TREE
	if rng:NextNumber() < tree.chance then
		local name = tree.names[rng:NextInteger(1, #tree.names)]
		local scale = rng:NextNumber(tree.height[1], tree.height[2]) / heightOf("Wild", name)
		local spot = yardSpot()
		local at = frame * spot
		put(parent, "Wild", name, CFrame.new(at) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0), scale)
		solid(parent, Vector3.new(2.2, 14, 2.2), CFrame.new(at + Vector3.new(0, 7, 0)))
	end

	local rocks = Config.ROCKS
	if rng:NextNumber() < rocks.chance then
		local centre = yardSpot()
		for _ = 1, rng:NextInteger(rocks.count[1], rocks.count[2]) do
			local name = rocks.names[rng:NextInteger(1, #rocks.names)]
			local scale = rng:NextNumber(rocks.size[1], rocks.size[2]) / heightOf("Wild", name)
			local at = frame * (centre + Vector3.new(rng:NextNumber(-3, 3), 0, rng:NextNumber(-2, 2)))
			local model = put(
				parent,
				"Wild",
				name,
				CFrame.new(at - Vector3.new(0, 0.25, 0)) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0),
				scale
			)
			if model then
				local size = model:GetExtentsSize() * 0.7
				solid(parent, size, CFrame.new(at + Vector3.new(0, size.Y / 2 - 0.25, 0)))
			end
		end
	end

	if rng:NextNumber() < Config.FIRE.chance then
		-- out front, to one side of the path
		local side = if rng:NextNumber() < 0.5 then -1 else 1
		local x = math.clamp(info.front.X + side * rng:NextNumber(6, 9), -w + 2, w - 2)
		fire(parent, frame * CFrame.new(x, 0, -d - rng:NextNumber(5, 7.5)))
	end
end

return TownYard
