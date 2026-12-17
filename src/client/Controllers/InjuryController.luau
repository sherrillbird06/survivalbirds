--!strict
-- How hurt you are, without a health bar (the game has no HUD): below about two-thirds health
-- your heart starts to pound in your ears, faster and louder the worse it gets, and the world
-- drains of colour and darkens; near death it's slow-motion grey with a red edge to it. A hit
-- also blurs your sight for a moment, more the harder it was. Healing brings it all back.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local Audio = require(ReplicatedStorage.Shared.Config.Audio)

local HURT_FROM = 0.68 -- health share where the heartbeat starts
local player = Players.LocalPlayer

local InjuryController = { priority = 62 }

function InjuryController.start()
	local heart = Instance.new("Sound")
	heart.Name = "Heartbeat"
	heart.SoundId = Audio.HEARTBEAT.id
	heart.Looped = true
	heart.Volume = 0
	heart.Parent = SoundService
	local grade = Instance.new("ColorCorrectionEffect")
	grade.Name = "AG_Injury"
	grade.Parent = Lighting
	local blur = Instance.new("BlurEffect")
	blur.Name = "AG_HitBlur"
	blur.Size = 0
	blur.Parent = Lighting

	local severity = 0
	local lastHealth = -1
	local shock = 0
	player.CharacterAdded:Connect(function()
		lastHealth = -1
		shock = 0
	end)
	local function profiledInjury(dt: number)
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local share = if humanoid and humanoid.MaxHealth > 0 then humanoid.Health / humanoid.MaxHealth else 1
		if humanoid and humanoid.Health <= 0 then
			share = 1 -- the death screen takes over
		end
		-- a hit blurs your sight for a moment, by how much it took
		if humanoid and lastHealth >= 0 and humanoid.Health < lastHealth then
			shock = math.min(1, shock + (lastHealth - humanoid.Health) / humanoid.MaxHealth * 3)
		end
		lastHealth = if humanoid then humanoid.Health else -1
		shock = math.max(0, shock - dt * 2.2)
		blur.Size = shock * 10

		local target = math.clamp((HURT_FROM - share) / HURT_FROM, 0, 1)
		severity += (target - severity) * math.min(1, dt * 3)
		if severity > 0.02 then
			if not heart.IsPlaying then
				heart:Play()
			end
			heart.Volume = Audio.HEARTBEAT.volume * (0.35 + 0.65 * severity)
			heart.PlaybackSpeed = 0.9 + severity * 0.9
		elseif heart.IsPlaying then
			heart:Stop()
		end
		-- the beat pulses the edges of the grade too
		local beat = 0.5 + 0.5 * math.sin(os.clock() * math.pi * 2 * (1.2 + severity * 1.3))
		grade.Saturation = -0.75 * severity
		grade.Contrast = 0.12 * severity
		grade.Brightness = -0.08 * severity * (0.7 + 0.3 * beat)
		grade.TintColor = Color3.new(1, 1, 1)
			:Lerp(Color3.fromRGB(255, 190, 180), math.max(0, severity - 0.6) * 1.5)
	end
	RunService.RenderStepped:Connect(function(dt: number)
		debug.profilebegin("AG_Injury")
		profiledInjury(dt)
		debug.profileend()
	end)
end

return InjuryController
