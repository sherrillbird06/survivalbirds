--!strict
-- Breath in the cold air (docs/DESIGN_AGENT_PROMPT.md section 10): every few seconds a small puff
-- of breath leaves each person near you, from the mouth, or from the mask's valve if they wear
-- one, and drifts off on the wind. Not in the clean, warmer air of the Undercroft. Local only,
-- for the nearest people, so it costs the same however many are on the server.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CombatConfig = require(ReplicatedStorage.Shared.Config.Combat)
local Effects = require(ReplicatedStorage.Shared.Config.Effects)

local BreathController = { priority = 91 }

local RANGE = 60 -- studs from the camera
local MOST = 12 -- people breathing at once
local PERIOD = NumberRange.new(3.0, 4.2) -- seconds between breaths, a little different for each
local MOUTH = CFrame.new(0, -0.3, -0.62) -- head space
local VALVE = CFrame.new(0, -0.5, -0.78) -- a mask's exhale valve, lower and further out

type Breather = { emitter: ParticleEmitter, attachment: Attachment, nextAt: number, period: number }
local breathers: { [Model]: Breather } = {}

local function make(head: BasePart): Breather
	local attachment = Instance.new("Attachment")
	attachment.Name = "AG_Breath"
	attachment.CFrame = MOUTH
	attachment.Parent = head
	local e = Instance.new("ParticleEmitter")
	e.Texture = Effects.TEXTURES.smoke
	e.Rate = 0
	e.Lifetime = NumberRange.new(1.1, 1.8)
	e.Speed = NumberRange.new(0.6, 1.1)
	e.EmissionDirection = Enum.NormalId.Front
	e.SpreadAngle = Vector2.new(18, 18)
	e.Acceleration = Vector3.new(0, 0.35, 0)
	e.Drag = 2.2
	e.WindAffectsDrag = true
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-30, 30)
	e.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.12),
		NumberSequenceKeypoint.new(1, 0.85),
	})
	e.Color = ColorSequence.new(Color3.fromRGB(226, 230, 232))
	e.LightEmission = 0.05
	e.LightInfluence = 1
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.12, 0.62),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.Parent = attachment
	local period = PERIOD.Min + math.random() * (PERIOD.Max - PERIOD.Min)
	return {
		emitter = e,
		attachment = attachment,
		nextAt = os.clock() + math.random() * period,
		period = period,
	}
end

local function drop(model: Model)
	local b = breathers[model]
	if b then
		b.attachment:Destroy()
		breathers[model] = nil
	end
end

-- Everyone who breathes: players and the human NPCs (tagged as combatants, with an R15 body;
-- creatures are combatants too, but have no torso).
local function people(): { Model }
	local list = {}
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(list, player.Character)
		end
	end
	for _, model in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
		if
			model:IsA("Model")
			and model:FindFirstChild("UpperTorso")
			and Players:GetPlayerFromCharacter(model) == nil
		then
			table.insert(list, model)
		end
	end
	return list
end

function BreathController.start()
	local nextScan = 0
	local near: { Model } = {}
	local function profiledBreath()
		local camera = Workspace.CurrentCamera
		if camera == nil then
			return
		end
		local now = os.clock()
		local eye = camera.CFrame.Position
		if now >= nextScan then
			nextScan = now + 0.5
			type Candidate = { model: Model, distance: number }
			local candidates: { Candidate } = {}
			for _, model in people() do
				local head = model:FindFirstChild("Head")
				local humanoid = model:FindFirstChildOfClass("Humanoid")
				if head and head:IsA("BasePart") and humanoid and humanoid.Health > 0 then
					local distance = (head.Position - eye).Magnitude
					if distance <= RANGE and model:GetAttribute("CleanAir") ~= true then
						table.insert(candidates, { model = model, distance = distance })
					end
				end
			end
			table.sort(candidates, function(a, b)
				return a.distance < b.distance
			end)
			local keep: { [Model]: boolean } = {}
			near = {}
			for i = 1, math.min(MOST, #candidates) do
				keep[candidates[i].model] = true
				table.insert(near, candidates[i].model)
			end
			for model in breathers do
				if not keep[model] or model.Parent == nil then
					drop(model)
				end
			end
		end
		for _, model in near do
			local head = model:FindFirstChild("Head")
			if head == nil or not head:IsA("BasePart") then
				continue
			end
			local b = breathers[model]
			if b == nil or b.attachment.Parent ~= head then
				if b then
					drop(model)
				end
				b = make(head)
				breathers[model] = b
			end
			if now >= b.nextAt then
				-- harder breathing when running
				local humanoid = model:FindFirstChildOfClass("Humanoid")
				local running = humanoid
					and humanoid.MoveDirection.Magnitude > 0.5
					and head.AssemblyLinearVelocity.Magnitude > 14
				b.nextAt = now + b.period * (if running then 0.55 else 1)
				local masked = model:GetAttribute("MaskModel") ~= nil
				b.attachment.CFrame = if masked then VALVE else MOUTH
				b.emitter:Emit(if masked then 2 else 3)
			end
		end
	end
	RunService.Heartbeat:Connect(function()
		debug.profilebegin("AG_Breath")
		profiledBreath()
		debug.profileend()
	end)
end

return BreathController
