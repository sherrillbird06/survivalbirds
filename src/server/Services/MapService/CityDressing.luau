--!strict
-- The foggy-street reference on the modelled city (Config/CityDressing): ivy climbing the walls
-- and spilling from the cornices, spray-painted tags on the ground floors, lines of crowd-control
-- barriers at the crossings (some knocked flat), and skybridges between tall buildings that face
-- each other across a road. Every choice comes from a Random of the spot's own, so the district's
-- sequence (and everything placed after it) never moves.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.CityDressing)

local CityDressing = {}

local function source(): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	return assets and assets:FindFirstChild("CityDressing")
end

local function piece(name: string): Model?
	local kit = source()
	local model = kit and kit:FindFirstChild(name)
	return if model and model:IsA("Model") then model else nil
end

function CityDressing.ready(): boolean
	return piece("IvyRiseA") ~= nil
end

local function spotRandom(position: Vector3, salt: number): Random
	return Random.new(math.floor(position.X * 13 + position.Z * 7 + salt))
end

local function put(parent: Instance, name: string, frame: CFrame): Model?
	local template = piece(name)
	if template == nil then
		return nil
	end
	local model = template:Clone()
	model:PivotTo(frame)
	model.Parent = parent
	return model
end

-- The four walls of a building's body: a point at the foot of each, its outward normal, its width.
local function walls(body: BasePart): { { foot: Vector3, normal: Vector3, across: Vector3, width: number } }
	local cf, size = body.CFrame, body.Size
	local base = cf * CFrame.new(0, -size.Y / 2, 0)
	local out = {}
	local faces: { { dir: Vector3, reach: number, width: number } } = {
		{ dir = Vector3.new(0, 0, -1), reach = size.Z / 2, width = size.X },
		{ dir = Vector3.new(0, 0, 1), reach = size.Z / 2, width = size.X },
		{ dir = Vector3.new(-1, 0, 0), reach = size.X / 2, width = size.Z },
		{ dir = Vector3.new(1, 0, 0), reach = size.X / 2, width = size.Z },
	}
	for _, face in faces do
		local normal = cf:VectorToWorldSpace(face.dir)
		table.insert(out, {
			foot = base.Position + normal * face.reach,
			normal = normal,
			across = Vector3.new(normal.Z, 0, -normal.X).Unit, -- up x normal
			width = face.width,
		})
	end
	return out
end

-- Growth and tags on one modelled building (its body from MapService/Buildings), kept off the
-- ways in (`keepout`: points at their feet and how far round them to stay clear).
function CityDressing.building(
	parent: Instance,
	body: BasePart,
	keepout: { { position: Vector3, radius: number } }?
)
	if not CityDressing.ready() then
		return
	end
	local function clear(at: Vector3, spread: number): boolean
		local list: { { position: Vector3, radius: number } } = keepout or {}
		for _, entry in list do
			local flat = Vector3.new(at.X - entry.position.X, 0, at.Z - entry.position.Z)
			if flat.Magnitude < entry.radius + spread then
				return false
			end
		end
		return true
	end
	local rng = spotRandom(body.Position, 11)
	local sides = walls(body)
	local height = body.Size.Y
	local rise = Config.IVY_RISE
	if rng:NextNumber() < rise.chance then
		for _ = 1, rng:NextInteger(1, rise.most) do
			local wall = sides[rng:NextInteger(1, #sides)]
			local name = if height > 45 and rng:NextNumber() < 0.5
				then "IvyRiseC"
				elseif rng:NextNumber() < 0.6 then "IvyRiseB"
				else "IvyRiseA"
			local at = wall.foot + wall.across * rng:NextNumber(-wall.width * 0.4, wall.width * 0.4)
			if clear(at, if name == "IvyRiseC" then 8 else 6) then
				put(parent, name, CFrame.lookAt(at + wall.normal * 0.06, at + wall.normal * 2))
			end
		end
	end
	local hang = Config.IVY_HANG
	if rng:NextNumber() < hang.chance then
		for _ = 1, rng:NextInteger(1, hang.most) do
			local wall = sides[rng:NextInteger(1, #sides)]
			local at = wall.foot
				+ Vector3.yAxis * (height - 2.5)
				+ wall.across * rng:NextNumber(-wall.width * 0.35, wall.width * 0.35)
			put(
				parent,
				if rng:NextNumber() < 0.5 then "IvyHangA" else "IvyHangB",
				CFrame.lookAt(at + wall.normal * 0.4, at + wall.normal * 2)
			)
		end
	end
	local tags = Config.GRAFFITI
	if rng:NextNumber() < tags.chance then
		for _ = 1, rng:NextInteger(1, tags.most) do
			local wall = sides[rng:NextInteger(1, #sides)]
			local at = wall.foot
				+ wall.across * rng:NextNumber(-wall.width * 0.35, wall.width * 0.35)
				+ Vector3.yAxis * rng:NextNumber(tags.height[1], tags.height[2])
			if not clear(at, tags.size.X / 2) then
				continue
			end
			local holder = Instance.new("Part")
			holder.Name = "Graffiti"
			holder.Anchored = true
			holder.CanCollide = false
			holder.CanQuery = false
			holder.CanTouch = false
			holder.Transparency = 1
			holder.Size = Vector3.new(tags.size.X, tags.size.Y, 0.05)
			holder.CFrame = CFrame.lookAt(at + wall.normal * 0.08, at + wall.normal * 2)
				* CFrame.Angles(0, 0, math.rad(rng:NextNumber(-4, 4)))
			local decal = Instance.new("Decal")
			decal.Texture = Config.TAGS[rng:NextInteger(1, #Config.TAGS)]
			decal.Face = Enum.NormalId.Front
			decal.Parent = holder
			holder.Parent = parent
		end
	end
end

-- A line of crowd-control barriers across part of the road near a crossing.
function CityDressing.barriers(parent: Instance, crossing: Vector3, roadWidth: number)
	if not CityDressing.ready() then
		return
	end
	local rng = spotRandom(crossing, 23)
	local tuning = Config.BARRIERS
	if rng:NextNumber() >= tuning.chance then
		return
	end
	-- along one of the four arms, a little way out from the junction, across the road
	local arms = { Vector3.xAxis, -Vector3.xAxis, Vector3.zAxis, -Vector3.zAxis }
	local arm = arms[rng:NextInteger(1, 4)]
	local across = Vector3.new(arm.Z, 0, -arm.X) -- up x arm
	local start = crossing
		+ arm * (roadWidth * 0.5 + rng:NextNumber(6, 20))
		- across * (roadWidth * 0.5 - 2)
		+ Vector3.yAxis * 0.6
	local count = rng:NextInteger(tuning.count[1], tuning.count[2])
	local skew = rng:NextNumber(-0.25, 0.25)
	for k = 0, count - 1 do
		local at = start + across * (k * 7.8) + arm * (k * skew * 2)
		-- the barrier's length runs along its X: line it up across the road
		local frame = CFrame.fromMatrix(at, across, Vector3.yAxis)
			* CFrame.Angles(0, rng:NextNumber(-0.12, 0.12), 0)
		if rng:NextNumber() < tuning.fallen then
			-- knocked flat, skewed off the line
			frame = CFrame.new(at + arm * rng:NextNumber(1, 4))
				* CFrame.Angles(0, rng:NextNumber(0, math.pi), 0)
				* CFrame.Angles(math.pi / 2, 0, 0)
				* CFrame.new(0, 0, -0.3)
		end
		local model = put(parent, "CrowdBarrier", frame)
		if model then
			for _, part in model:GetDescendants() do
				if part:IsA("BasePart") then
					part.CanCollide = true
					part.CanQuery = true
				end
			end
		end
	end
end

-- Stretches a placed piece along its own X by `factor`.
local function stretch(model: Model, factor: number)
	local pivot = model:GetPivot()
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local rel = pivot:ToObjectSpace(part.CFrame)
			local axis = rel.Rotation:VectorToObjectSpace(Vector3.xAxis)
			part.Size = part.Size
				* (
					Vector3.one
					+ Vector3.new(math.abs(axis.X), math.abs(axis.Y), math.abs(axis.Z)) * (factor - 1)
				)
			part.CFrame = pivot * CFrame.new(rel.X * factor, rel.Y, rel.Z) * rel.Rotation
		end
	end
end

-- Skybridges between pairs of tall modelled buildings that face each other across a road.
function CityDressing.skybridges(parent: Instance, bodies: { BasePart })
	if not CityDressing.ready() then
		return
	end
	local tuning = Config.SKYBRIDGE
	local used: { [BasePart]: boolean } = {}
	for i, a in bodies do
		for j = i + 1, #bodies do
			local b = bodies[j]
			if used[a] or used[b] or a.Size.Y < tuning.minHeight or b.Size.Y < tuning.minHeight then
				continue
			end
			local delta = b.Position - a.Position
			-- facing across a road along Z or along X, nearly in line
			local alongZ = math.abs(delta.X) < tuning.aligned
			local alongX = math.abs(delta.Z) < tuning.aligned
			if not (alongZ or alongX) then
				continue
			end
			local dir = if alongZ
				then Vector3.zAxis * math.sign(delta.Z)
				else Vector3.xAxis * math.sign(delta.X)
			local halfA = if alongZ then a.Size.Z / 2 else a.Size.X / 2
			local halfB = if alongZ then b.Size.Z / 2 else b.Size.X / 2
			-- the bodies are turned 0 or 180 degrees, so their half extents hold either way
			local gap = math.abs(if alongZ then delta.Z else delta.X) - halfA - halfB
			if gap < tuning.gap[1] or gap > tuning.gap[2] then
				continue
			end
			local rng = spotRandom((a.Position + b.Position) / 2, 37)
			if rng:NextNumber() >= tuning.chance then
				continue
			end
			local lowest = math.min(a.Size.Y, b.Size.Y)
			local y = math.floor(lowest * rng:NextNumber(0.35, 0.6) / 4) * 4 + 1
			local start = Vector3.new(a.Position.X, y, a.Position.Z) + dir * (halfA - 0.5)
			if alongZ then
				start = Vector3.new((a.Position.X + b.Position.X) / 2, y, start.Z)
			else
				start = Vector3.new(start.X, y, (a.Position.Z + b.Position.Z) / 2)
			end
			-- the piece runs along its model's -X (Blender +x), so its frame faces back
			local model = put(parent, "Skybridge", CFrame.fromMatrix(start, -dir, Vector3.yAxis))
			if model then
				stretch(model, (gap + 1) / tuning.length)
				used[a] = true
				used[b] = true
			end
		end
	end
end

return CityDressing
