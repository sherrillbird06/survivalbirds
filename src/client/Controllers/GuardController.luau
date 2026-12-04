--!strict
-- The guard (Config/Guard, GuardService): F or L1 raises it, with the knife out or bare-handed;
-- a tap parries, holding blocks. Near something to pick up, F is the pickup instead. Every
-- guarded hit anyone takes throws sparks and a clang at the guard (GuardEvent).

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Debris = game:GetService("Debris")
local CollectionService = game:GetService("CollectionService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Types = require(Shared.Types)
local CombatConfig = require(Shared.Config.Combat)
local InputController = require(script.Parent.InputController)
local WeaponController = require(script.Parent.WeaponController)
local SoundController = require(script.Parent.SoundController)

local player = Players.LocalPlayer
local raised = false
local raisedAt = 0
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
	raisedAt = os.clock()
	Net.Guard:fireServer(value)
end

-- A flat ring of wind off the ground that widens and fades (the dodge), or a burst of light at
-- a blade (the parry), the way Deepwoken marks both.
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

local function flare(at: Vector3, color: Color3, size: number)
	local holder = Instance.new("Attachment")
	holder.WorldPosition = at
	holder.Parent = Workspace.Terrain
	local gui = Instance.new("BillboardGui")
	gui.Adornee = holder
	gui.Size = UDim2.fromScale(0.5, 0.5)
	gui.LightInfluence = 0
	local glow = Instance.new("ImageLabel")
	glow.BackgroundTransparency = 1
	glow.Size = UDim2.fromScale(1, 1)
	glow.Image = "rbxasset://textures/particles/sparkles_main.dds"
	glow.ImageColor3 = color
	glow.Parent = gui
	gui.Parent = holder
	TweenService:Create(gui, TweenInfo.new(0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Size = UDim2.fromScale(size, size),
	}):Play()
	TweenService
		:Create(glow, TweenInfo.new(0.32, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 0.08), {
			ImageTransparency = 1,
			Rotation = 45,
		})
		:Play()
	Debris:AddItem(holder, 0.5)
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

local function sparks(event: Types.GuardEvent)
	if event.kind == "Parried" then
		flare(event.position, Color3.fromRGB(255, 226, 140), 7)
		ring(event.position, Color3.fromRGB(255, 240, 200), 0.5, 3.2, 0.25)
	elseif event.kind == "Dodged" then
		return -- the roll already threw its ring when it started
	end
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

-- Seconds the guard has been up (the parry is drawn for the first moments).
function GuardController.raisedFor(): number?
	return if raised then os.clock() - raisedAt else nil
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
	-- the guard drops with a gun drawn, on death and on respawn, and when a stun lands (the server
	-- drops it then and won't take it back until it wears off: F goes up again after)
	WeaponController.EquippedChanged:Connect(function()
		if raised and not canGuard() then
			setRaised(false)
		end
	end)
	local function watchStun(character: Model)
		character:GetAttributeChangedSignal("StunnedUntil"):Connect(function()
			if character:GetAttribute("StunnedUntil") ~= nil then
				setRaised(false)
			end
		end)
	end
	player.CharacterAdded:Connect(function(character: Model)
		raised = false
		watchStun(character)
	end)
	if player.Character then
		watchStun(player.Character)
	end
	-- every combatant's dodge throws its wind ring
	local function watch(instance: Instance)
		if instance:IsA("Model") then
			local model = instance :: Model
			model:GetAttributeChangedSignal("DodgeAt"):Connect(function()
				if model:GetAttribute("DodgeAt") ~= nil then
					dodged(model)
				end
			end)
		end
	end
	CollectionService:GetInstanceAddedSignal(CombatConfig.COMBATANT_TAG):Connect(watch)
	for _, instance in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
		watch(instance)
	end
end

return GuardController
