--!strict
-- The dodge's look (Config/Dodge, DodgeService): every combatant's roll throws a wind ring round
-- its feet and a puff of dust behind, from the DodgeAt attribute the server stamps.

local CollectionService = game:GetService("CollectionService")
local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local CombatConfig = require(ReplicatedStorage.Shared.Config.Combat)
local SoundController = require(script.Parent.SoundController)

local watched: { [Model]: boolean } = setmetatable({}, { __mode = "k" }) :: any

local DodgeController = { priority = 46 }

-- A flat ring of wind off the ground that widens and fades.
local function ring(at: Vector3, color: Color3, from: number, to: number, seconds: number)
	local holder = Instance.new("Part")
	holder.Anchored = true
	holder.CanCollide = false
	holder.CanQuery = false
	holder.CanTouch = false
	holder.Transparency = 1
	holder.Size = Vector3.one * 0.2
	holder.CFrame = CFrame.new(at) * CFrame.Angles(math.pi / 2, 0, 0)
	holder.Parent = Workspace
	local band = Instance.new("CylinderHandleAdornment")
	band.Adornee = holder
	band.Color3 = color
	band.Height = 0.06
	band.Radius = from
	band.InnerRadius = from * 0.86
	band.Transparency = 0.25
	band.Parent = holder
	TweenService:Create(band, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Radius = to,
		InnerRadius = to * 0.93,
		Transparency = 1,
	}):Play()
	Debris:AddItem(holder, seconds + 0.1)
end

-- A dodge: a wind ring round the feet and a puff of dust behind.
local function dodged(model: Model)
	local root = model:FindFirstChild("HumanoidRootPart")
	if root == nil or not root:IsA("BasePart") then
		return
	end
	local feet = root.Position - Vector3.yAxis * 2.6
	ring(feet, Color3.fromRGB(236, 236, 228), 1.2, 6, 0.4)
	ring(feet + Vector3.yAxis * 0.4, Color3.fromRGB(210, 214, 220), 0.8, 4, 0.3)
	local dust = Instance.new("Part")
	dust.Anchored = true
	dust.CanCollide = false
	dust.CanQuery = false
	dust.CanTouch = false
	dust.Transparency = 1
	dust.Size = Vector3.one * 0.2
	dust.Position = feet + Vector3.yAxis * 0.3
	local emitter = Instance.new("ParticleEmitter")
	emitter.Texture = "rbxasset://textures/particles/smoke_main.dds"
	emitter.Color = ColorSequence.new(Color3.fromRGB(176, 168, 150))
	emitter.Transparency =
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(1, 1) })
	emitter.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(1, 3) })
	emitter.Lifetime = NumberRange.new(0.4, 0.7)
	emitter.Speed = NumberRange.new(3, 6)
	emitter.SpreadAngle = Vector2.new(80, 20)
	emitter.Enabled = false
	emitter.Parent = dust
	dust.Parent = Workspace
	emitter:Emit(10)
	Debris:AddItem(dust, 1)
	SoundController.playAt("Draw", root.Position)
end

local function watch(instance: Instance)
	if instance:IsA("Model") and not watched[instance] then
		local model = instance :: Model
		watched[model] = true
		model:GetAttributeChangedSignal("DodgeAt"):Connect(function()
			if model:GetAttribute("DodgeAt") ~= nil then
				dodged(model)
			end
		end)
	end
end

function DodgeController.start()
	CollectionService:GetInstanceAddedSignal(CombatConfig.COMBATANT_TAG):Connect(watch)
	for _, instance in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
		watch(instance)
	end
end

return DodgeController
