--!strict
-- The guard (Config/Guard, GuardService): F or L1 raises it, with the knife out or bare-handed;
-- a tap parries, holding blocks. Near something to pick up, F is the pickup instead. Every
-- guarded hit anyone takes throws sparks and a clang at the guard (GuardEvent).

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Debris = game:GetService("Debris")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Types = require(Shared.Types)
local InputController = require(script.Parent.InputController)
local WeaponController = require(script.Parent.WeaponController)
local SoundController = require(script.Parent.SoundController)

local player = Players.LocalPlayer
local raised = false
local shownPrompts: { [ProximityPrompt]: boolean } = {}

local SPARK: { [string]: { color: Color3, count: number, speed: number, sound: string } } = {
	Parried = { color = Color3.fromRGB(255, 236, 170), count = 26, speed = 22, sound = "Hit_Metal" },
	Blocked = { color = Color3.fromRGB(255, 196, 120), count = 8, speed = 12, sound = "Hit_Wood" },
	Broken = { color = Color3.fromRGB(255, 120, 90), count = 18, speed = 16, sound = "Hit_Metal" },
}

local GuardController = { priority = 46 }

-- Fires once, on the frame anyone's guard turns a hit; the local player's own result also
-- flashes on the HUD (HudController/Posture).
GuardController.Result = Instance.new("BindableEvent")

local function canGuard(): boolean
	local def = WeaponController.getEquipped()
	return def == nil or def.melee == true
end

local function promptInReach(): boolean
	for prompt in shownPrompts do
		if prompt.Parent and prompt.KeyboardKeyCode == Enum.KeyCode.F then
			return true
		end
	end
	return false
end

local function setRaised(value: boolean)
	if raised == value then
		return
	end
	raised = value
	Net.Guard:fireServer(value)
end

local function sparks(event: Types.GuardEvent)
	local look = SPARK[event.kind]
	if look == nil then
		return
	end
	local holder = Instance.new("Part")
	holder.Anchored = true
	holder.CanCollide = false
	holder.CanQuery = false
	holder.CanTouch = false
	holder.Transparency = 1
	holder.Size = Vector3.one * 0.2
	holder.Position = event.position
	local emitter = Instance.new("ParticleEmitter")
	emitter.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	emitter.Color = ColorSequence.new(look.color)
	emitter.LightEmission = 1
	emitter.Size =
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 0) })
	emitter.Lifetime = NumberRange.new(0.15, 0.35)
	emitter.Speed = NumberRange.new(look.speed * 0.5, look.speed)
	emitter.SpreadAngle = Vector2.new(70, 70)
	emitter.Drag = 6
	emitter.Enabled = false
	emitter.Parent = holder
	local flash = Instance.new("PointLight")
	flash.Color = look.color
	flash.Range = if event.kind == "Parried" then 12 else 6
	flash.Brightness = if event.kind == "Parried" then 4 else 1.5
	flash.Parent = holder
	holder.Parent = Workspace
	emitter:Emit(look.count)
	Debris:AddItem(holder, 0.6)
	task.delay(0.08, function()
		flash.Enabled = false
	end)
	SoundController.playAt(look.sound, event.position)
	if event.model == player.Character then
		GuardController.Result:Fire(event.kind)
	end
end

function GuardController.isRaised(): boolean
	return raised
end

function GuardController.init()
	InputController.on("Block", function(pressed: boolean): boolean?
		if pressed then
			if promptInReach() or not canGuard() then
				return false -- the pickup prompt takes F
			end
			setRaised(true)
			return true
		end
		local was = raised
		setRaised(false)
		return was
	end)
	ProximityPromptService.PromptShown:Connect(function(prompt: ProximityPrompt)
		shownPrompts[prompt] = true
	end)
	ProximityPromptService.PromptHidden:Connect(function(prompt: ProximityPrompt)
		shownPrompts[prompt] = nil
	end)
	Net.GuardEvent:onClient(sparks)
end

function GuardController.start()
	-- the guard drops with a gun drawn, on death and on respawn
	WeaponController.EquippedChanged:Connect(function()
		if raised and not canGuard() then
			setRaised(false)
		end
	end)
	player.CharacterAdded:Connect(function()
		raised = false
	end)
end

return GuardController
