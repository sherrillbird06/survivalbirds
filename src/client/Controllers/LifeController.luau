--!strict
-- Small life around the player (Config/Life): leaves tumbling down under the trees, dust and
-- pollen drifting through the light, and flies over rubbish piles. Everything is local and
-- follows the camera, so it costs the same anywhere on the map, and rides the global wind.

local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Life = require(Shared.Config.Life)
local Map = require(Shared.Config.Map)

local LifeController = { priority = 90 }

local function holder(name: string, size: Vector3): BasePart
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part.Size = size
	part.Parent = Workspace.CurrentCamera
	return part
end

local function leaves(part: BasePart): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Texture = Life.LEAF_SPRITE
	e.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid2x2
	e.FlipbookMode = Enum.ParticleFlipbookMode.Random
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.EmissionDirection = Enum.NormalId.Bottom
	e.Rate = 0
	e.Lifetime = NumberRange.new(9, 14)
	e.Speed = NumberRange.new(0.5, 1.5)
	e.Acceleration = Vector3.new(0, -1.6, 0)
	e.Drag = 1.1
	e.WindAffectsDrag = true
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-160, 160)
	e.Size = NumberSequence.new(0.45, 0.6)
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.05, 0),
		NumberSequenceKeypoint.new(0.9, 0),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.LightInfluence = 1
	e.Parent = part
	return e
end

local function dust(part: BasePart): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Texture = Life.DOT
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.Rate = Life.DUST_RATE
	e.Lifetime = NumberRange.new(6, 10)
	e.Speed = NumberRange.new(0.1, 0.4)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Drag = 3
	e.WindAffectsDrag = true
	e.Size = NumberSequence.new(0.06, 0.1)
	e.Color = ColorSequence.new(Color3.fromRGB(236, 230, 206))
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.3, 0.45),
		NumberSequenceKeypoint.new(0.7, 0.45),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.LightEmission = 0.4
	e.LightInfluence = 0.6
	e.Parent = part
	return e
end

local function flies(target: Instance)
	local anchor = if target:IsA("BasePart") then target else target:FindFirstChildWhichIsA("BasePart", true)
	if anchor == nil or anchor:FindFirstChild("Flies") then
		return
	end
	local at = Instance.new("Attachment")
	at.Name = "Flies"
	at.WorldPosition = (if target:IsA("Model") then target:GetPivot().Position else anchor.Position)
		+ Vector3.new(0, 1.8, 0)
	at.Parent = anchor
	local e = Instance.new("ParticleEmitter")
	e.Texture = Life.DOT
	e.Rate = 9
	e.Lifetime = NumberRange.new(0.8, 1.6)
	e.Speed = NumberRange.new(2, 4)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Drag = 5
	e.RotSpeed = NumberRange.new(-400, 400)
	e.Size = NumberSequence.new(0.07)
	e.Color = ColorSequence.new(Color3.fromRGB(18, 18, 18))
	e.LightInfluence = 0
	e.Parent = at
end

function LifeController.start()
	local leafHolder = holder("LifeLeaves", Life.LEAF_BOX)
	local dustHolder = holder("LifeDust", Life.DUST_BOX)
	local leafEmitter = leaves(leafHolder)
	local dustEmitter = dust(dustHolder)
	local style: string? = nil
	local nextCheck = 0
	RunService.Heartbeat:Connect(function()
		local camera = Workspace.CurrentCamera
		if camera == nil then
			return
		end
		local at = camera.CFrame.Position
		leafHolder.CFrame = CFrame.new(at + Vector3.new(0, Life.LEAF_HEIGHT, 0))
		dustHolder.CFrame = CFrame.new(at)
		local now = os.clock()
		if now >= nextCheck then
			nextCheck = now + 1
			local district = Map.districtAt(at.X, at.Z)
			style = if district then district.style else nil
			leafEmitter.Rate = if style then Life.LEAVES[style] or 0 else 0
			-- dust only shows in daylight
			local hour = Lighting.ClockTime
			dustEmitter.Rate = if hour > 7 and hour < 18.5 then Life.DUST_RATE else 0
		end
	end)
	-- flies over rubbish, but only near you: swarms far away cost nothing
	task.spawn(function()
		while true do
			task.wait(1.5)
			local camera = Workspace.CurrentCamera
			if camera then
				local at = camera.CFrame.Position
				for _, target in CollectionService:GetTagged(Life.FLIES_TAG) do
					local where = if target:IsA("Model")
						then target:GetPivot().Position
						elseif target:IsA("BasePart") then target.Position
						else nil
					if where and (where - at).Magnitude < Life.FLIES_RANGE then
						flies(target)
					end
				end
			end
		end
	end)
end

return LifeController
