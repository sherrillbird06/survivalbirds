--!strict
-- What being shot feels like, and it never takes control away: a red edge that spikes
-- with the size of the hit, an arc showing where it came from, a short camera jolt,
-- and at low health a lasting dark edge with the colour draining. Death cuts the
-- screen to black until you're back.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local CameraController = require(script.Parent.Parent.CameraController)

type Arc = { holder: Frame, image: ImageLabel, from: Vector3?, startedAt: number }

local VIGNETTE = "rbxassetid://133298789854196"
local ARC = "rbxassetid://138461606456785"
local ARC_COUNT = 5
local ARC_TIME = 1.4
local ARC_RADIUS = 150
local ARC_SIZE = Vector2.new(190, 62)
local EDGE_DECAY = 2.6
local LOW_HEALTH = 0.35

local player = Players.LocalPlayer

local DamageFeedback = {}

function DamageFeedback.mount(gui: ScreenGui): ((dt: number) -> ())?
	local edge = Instance.new("ImageLabel")
	edge.Name = "DamageEdge"
	edge.Image = VIGNETTE
	edge.ImageColor3 = Color3.fromRGB(150, 14, 10)
	edge.ImageTransparency = 1
	edge.BackgroundTransparency = 1
	edge.Size = UDim2.fromScale(1, 1)
	edge.ZIndex = -2
	edge.Parent = gui

	local blackout = Instance.new("Frame")
	blackout.Name = "DeathBlackout"
	blackout.Size = UDim2.fromScale(1, 1)
	blackout.BackgroundColor3 = Color3.new(0, 0, 0)
	blackout.BorderSizePixel = 0
	blackout.Visible = false
	blackout.ZIndex = 1000
	blackout.Parent = gui

	local arcs: { Arc } = {}
	for index = 1, ARC_COUNT do
		local holder = Instance.new("Frame")
		holder.Name = `DamageArc{index}`
		holder.AnchorPoint = Vector2.new(0.5, 0.5)
		holder.Position = UDim2.fromScale(0.5, 0.5)
		holder.Size = UDim2.fromOffset(1, 1)
		holder.BackgroundTransparency = 1
		holder.Parent = gui
		local image = Instance.new("ImageLabel")
		image.Image = ARC
		image.AnchorPoint = Vector2.new(0.5, 0.5)
		image.Position = UDim2.fromOffset(0, -ARC_RADIUS)
		image.Size = UDim2.fromOffset(ARC_SIZE.X, ARC_SIZE.Y)
		image.BackgroundTransparency = 1
		image.ImageTransparency = 1
		image.Parent = holder
		arcs[index] = { holder = holder, image = image, from = nil, startedAt = -math.huge }
	end
	local nextArc = 1

	local grade = Instance.new("ColorCorrectionEffect")
	grade.Name = "AG_LowHealth"
	grade.Parent = Lighting

	local spike = 0

	Net.DamageTaken:onClient(function(taken: Types.DamageTaken)
		spike = math.min(1, spike + 0.3 + taken.power * 0.7)
		CameraController.shake(0.22 + taken.power * 0.4)
		CameraController.recoil(
			math.rad(0.5 + taken.power * 1.6),
			math.rad((math.random() - 0.5) * (0.6 + taken.power * 2))
		)
		if taken.from then
			local arc = arcs[nextArc]
			nextArc = nextArc % ARC_COUNT + 1
			arc.from = taken.from
			arc.startedAt = os.clock()
		end
	end)

	return function(dt: number)
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local ratio = if humanoid and humanoid.MaxHealth > 0 then humanoid.Health / humanoid.MaxHealth else 1
		local alive = humanoid ~= nil and humanoid.Health > 0
		local now = os.clock()

		spike = math.max(0, spike - EDGE_DECAY * dt)
		local low = if alive then math.clamp(1 - ratio / LOW_HEALTH, 0, 1) else 0
		local pulse = low * (0.32 + 0.1 * math.sin(now * 5))
		edge.ImageTransparency = 1 - math.clamp(math.max(pulse, spike * 0.85), 0, 1)
		grade.Saturation = -0.55 * low

		-- no character between lives: stays as it was, so the cut holds until the respawn
		if humanoid then
			blackout.Visible = not alive
		end

		local camera = Workspace.CurrentCamera
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		for _, arc in arcs do
			local age = (now - arc.startedAt) / ARC_TIME
			if age >= 1 or arc.from == nil or camera == nil or root == nil then
				arc.image.ImageTransparency = 1
			else
				local toward = (arc.from :: Vector3) - root.Position
				local look = camera.CFrame.LookVector
				local right = camera.CFrame.RightVector
				local angle = math.atan2(toward:Dot(right), toward:Dot(Vector3.new(look.X, 0, look.Z).Unit))
				arc.holder.Rotation = math.deg(angle)
				arc.image.ImageTransparency = age * age
			end
		end
	end
end

return DamageFeedback
